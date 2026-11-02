#!/usr/bin/env python3
"""Structural audit of the research Liberty view.

Checks what a router will actually consume, without pretending to be a Liberty
parser or a timing signoff:

  * every table's values grid has exactly len(index_1) rows and len(index_2)
    columns for the lu_table_template it names;
  * the template indices are strictly increasing;
  * no NaN, no negative delay, and every cell has at least one timing table;
  * the cell area matches the LEF SIZE and the pin count matches the LEF;
  * a capacitance is either a physical number (0, 200 fF] or explicitly
    declared UNMEASURED - a bare 0 fF is what let an earlier revision ship a
    fabricated Cin.

Exit status is 1 if any check fails, so the ledger can call it directly.
"""
from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "libs.ref" / "ETRI050_gen_sc_9t"


def lef_macros(text: str):
    """Yield (name, body) for LEF `MACRO <name> ... END <name>` blocks."""
    pattern = re.compile(r"^MACRO\s+(\S+)\s*$", re.M)
    matches = list(pattern.finditer(text))
    for index, match in enumerate(matches):
        name = match.group(1)
        end = re.search(r"^END\s+%s\s*$" % re.escape(name), text[match.end():], re.M)
        stop = match.end() + end.start() if end else len(text)
        yield name, text[match.end():stop]


def paren_blocks(text: str, header: str):
    """Yield (name, body) for `header (name) { ... }`, Liberty-style."""
    pattern = re.compile(r"\b%s\s*\(\s*([^)]*?)\s*\)\s*\{" % header)
    for match in pattern.finditer(text):
        depth, start = 0, match.end() - 1
        for index in range(start, len(text)):
            if text[index] == "{":
                depth += 1
            elif text[index] == "}":
                depth -= 1
                if depth == 0:
                    yield match.group(1).strip(), text[match.end():index]
                    break


def numbers(text: str):
    cleaned = text.replace('"', " ").replace("\\", " ").replace(",", " ")
    return [float(x) for x in cleaned.split() if x.strip()]


def parse_lef(path: Path):
    sizes, pins, lef_bodies = {}, {}, {}
    for name, body in lef_macros(path.read_text()):
        lef_bodies[name] = body
        size = re.search(r"\bSIZE\s+([\d.]+)\s+BY\s+([\d.]+)\s*;", body)
        if size:
            sizes[name] = float(size.group(1)) * float(size.group(2))
        pins[name] = len(re.findall(r"^\s*PIN\s+\S+\s*$", body, re.M))
    return sizes, pins, lef_bodies


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--liberty", type=Path,
                        default=LIB / "lib/ETRI050_gen_sc_9t_9t_research.lib")
    parser.add_argument("--lef", type=Path, default=LIB / "lef" / "ETRI050_gen_sc_9t.lef")
    args = parser.parse_args()
    text = args.liberty.read_text()
    sizes, lef_pins, lef_bodies = parse_lef(args.lef)
    templates = {}
    for name, body in paren_blocks(text, "lu_table_template"):
        axes = []
        for which in ("1", "2"):
            found = re.search(r"index_%s\s*\(([^)]*)\)\s*;" % which, body)
            axes.append(numbers(found.group(1)) if found else [])
        templates[name] = axes
    problems, tables, cells = [], 0, 0
    for cell, body in paren_blocks(text, "cell"):
        cells += 1
        area = re.search(r"\barea\s*:\s*([-\d.eE]+)\s*;", body)
        if area and cell in sizes and abs(float(area.group(1)) - sizes[cell]) > 0.51:
            problems.append("area %s: lib %s vs LEF %.1f"
                            % (cell, area.group(1), sizes[cell]))
        # The research view carries signal pins only; VDD/VSS stay in the LEF
        # (and in a PG pin section if a router needs them), so exclude them.
        pins = len(re.findall(r"\bpin\s*\(\s*\S+\s*\)\s*\{", body))
        expected = lef_pins.get(cell, 0) - len(re.findall(r"^\s*PIN\s+(VDD|VSS)\s*$",
                                                         lef_bodies.get(cell, ""), re.M))
        if cell in lef_pins and pins != expected:
            problems.append("pin count %s: lib %d vs LEF signal pins %d"
                            % (cell, pins, expected))
        found_table = False
        for table in re.finditer(
                r"\b(cell_rise|cell_fall|rise_transition|fall_transition)\s*\(\s*(\w+)\s*\)\s*\{([^}]*)\}",
                body):
            found_table = True
            tables += 1
            rows = re.findall(r"\"([^\"]*)\"", table.group(3))
            entries = [numbers(row) for row in rows]
            axes = templates.get(table.group(2))
            if axes is None:
                problems.append("table %s: unknown template %s" % (cell, table.group(2)))
                continue
            if axes[1]:
                expect_rows, expect_cols = len(axes[0]), len(axes[1])
            else:
                # A 1-D template (nldm_1xn) carries one quoted row whose length
                # is index_1, so the row/column roles swap.
                expect_rows, expect_cols = 1, len(axes[0])
            if len(entries) != expect_rows:
                problems.append("grid %s: %d rows for index_1=%d"
                                % (cell, len(entries), expect_rows))
            for row in entries:
                if len(row) != expect_cols:
                    problems.append("grid %s: row of %d values for index_2=%d"
                                    % (cell, len(row), expect_cols))
                    break
            flat = [value for row in entries for value in row]
            if any(math.isnan(v) or v < 0 for v in flat):
                problems.append("value sanity %s: NaN or negative entry" % cell)
        if not found_table:
            problems.append("cell %s: no timing table" % cell)
        for which, axis in templates.items():
            for index, series in enumerate(axis):
                if len(series) > 1 and any(b <= a for a, b in zip(series, series[1:])):
                    problems.append("index_%d not increasing in template %s"
                                    % (index + 1, which))
        for cap in re.finditer(r"\bcapacitance\s*:\s*([-\d.eE]+)\s*;", body):
            value = float(cap.group(1))
            if not 0 < value <= 200:
                problems.append("capacitance %s: %g outside (0, 200] fF" % (cell, value))
        for pin in re.findall(r"\bdirection\s*:\s*input\s*;", body):
            break
        if "direction : input" in body and "capacitance" not in body \
                and "UNMEASURED" not in body:
            problems.append("capacitance %s: neither a value nor an UNMEASURED note" % cell)
    if cells == 0:
        problems.append("library contains no characterized cells")
    covered = {cell for cell, _ in paren_blocks(text, "cell")}
    missing = sorted(set(sizes) - covered)
    print("liberty cells %d, LEF cells %d, timing tables %d" % (cells, len(sizes), tables))
    if missing:
        print("cells absent from the lib (%d): %s" % (len(missing), ", ".join(missing)))
    print("index violations %d" % len([p for p in problems if "not increasing" in p]))
    print("problems %d" % len(problems))
    for item in problems[:40]:
        print("  " + item)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
