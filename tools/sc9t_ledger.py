#!/usr/bin/env python3
"""Regenerate the 9T verification ledger from executed checks.

Every claim in libs.ref/ETRI050_gen_sc_9t/verification.json must come from a
run in this process: per-cell DRC/antenna, KLayout LVS against the shipped
CDL, extracted functional simulation, and a full lateral/stacked row matrix.
Nothing is inherited from a previous ledger.

Run inside ssh suzhou's librelane nix-shell.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import hashlib
import itertools
import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET
import klayout.db as db

import verify_sc_9t

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = "ETRI050_gen_sc_9t"
LIB = ROOT / "libs.ref" / LIBRARY
DRC_DECK = (ROOT / "libs.tech/klayout/etri_05um_converted_final.drc").resolve()
ANT_DECK = (ROOT / "libs.tech/klayout/etri_05um_ant.drc").resolve()
LVS_DECK = (ROOT / "libs.tech/klayout/etri_05um.lvs").resolve()


def run(command, log):
    log.parent.mkdir(parents=True, exist_ok=True)
    completed = subprocess.run([str(item) for item in command], text=True,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log.write_text(completed.stdout)
    return completed


def drc_items(report):
    if not report.is_file():
        return None, {}
    items = ET.parse(report).getroot().findall(".//items/item")
    categories = {}
    for item in items:
        name = (item.findtext("category") or "unknown").strip("'")
        categories[name] = categories.get(name, 0) + 1
    return len(items), categories


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "audit/sc9t_latest")
    parser.add_argument("--library-dir", type=Path, default=LIB)
    parser.add_argument("--write-ledger", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    library = args.library_dir.resolve()
    out = args.output_dir.resolve()
    if out.exists():
        raise SystemExit("evidence directory already exists: %s" % out)
    out.mkdir(parents=True)

    gds = library / "gds" / (LIBRARY + ".gds")
    lef = library / "lef" / (LIBRARY + ".lef")
    cdl = library / "cdl" / (LIBRARY + ".cdl")
    layout = db.Layout()
    layout.read(str(gds))
    boundary = layout.find_layer(235, 0)

    macros = {}
    for block in re.finditer(r"^MACRO\s+(\S+)\n(.*?)^END\s+\1\s*$", lef.read_text(), re.M | re.S):
        size = re.search(r"\n\s*SIZE\s+([\d.]+)\s+BY\s+([\d.]+)\s*;", block.group(2))
        macros[block.group(1)] = (float(size.group(1)), float(size.group(2))) if size else None
    cells = sorted(name for name in macros if layout.cell(name) is not None)
    fill = [name for name in cells if name.startswith("FILL")]
    logic = [name for name in cells if name not in fill]
    # Pin directions and widths come from the generator manifest; the functional
    # gate needs them to know which pin is an input and where the output is.
    manifest = json.loads((library / "manifest.json").read_text())
    specs_by_name = {spec["name"]: spec for spec in manifest["cells"]}

    geometry = {}
    for name in cells:
        bbox = db.Region(layout.cell(name).begin_shapes_rec(boundary)).bbox()
        width, height = (bbox.right - bbox.left) / 1000.0, (bbox.top - bbox.bottom) / 1000.0
        size = macros[name]
        geometry[name] = {
            "width_um": width, "height_um": height, "area_um2": width * height,
            "sites": width / 3.2, "size_matches_lef": bool(
                size and abs(width - size[0]) < 1e-6 and abs(height - size[1]) < 1e-6),
        }

    results = {"drc": {}, "antenna": {}, "lvs": {}}
    for kind, deck in (("drc", DRC_DECK), ("antenna", ANT_DECK)):
        for name in cells:
            report = out / kind / (name + ".lyrdb")
            completed = run(["klayout", "-b", "-r", deck, "-rd", "gdsfile=" + str(gds),
                             "-rd", "topcell=" + name, "-rd", "resultsfile=" + str(report)],
                            out / kind / (name + ".log"))
            items, categories = drc_items(report)
            results[kind][name] = {"passed": completed.returncode == 0 and items == 0,
                                   "returncode": completed.returncode,
                                   "items": items, "categories": categories}

    for name in logic:
        directory = out / "lvs" / name
        netlist = directory / "layout.spice"
        report = directory / "lvs.lvsdb"
        completed = run(["klayout", "-b", "-r", LVS_DECK, "-rd", "gdsfile=" + str(gds),
                         "-rd", "topcell=" + name, "-rd", "circuit=" + str(cdl),
                         "-rd", "reportfile=" + str(report), "-rd", "netlistfile=" + str(netlist)],
                        directory / "lvs.log")
        results["lvs"][name] = {"passed": completed.returncode == 0 and "LVS PASSED" in completed.stdout,
                                "log": str(directory / "lvs.log"), "netlist": str(netlist)}

    matrix_layout = db.Layout()
    matrix_layout.dbu = 0.001
    for cell in layout.each_cell():
        matrix_layout.create_cell(cell.name).copy_tree(cell)
    matrix = matrix_layout.create_cell("SC9T_ROW_MATRIX")
    widths = {name: round(geometry[name]["width_um"] * 1000) for name in cells}
    pitch = 2 * max(widths.values()) + 3 * max(widths[name] for name in fill) + 20000
    row = lateral = 0
    for left, right in itertools.product(cells, repeat=2):
        y = row * 100000
        for column, mirrored in enumerate((False, True)):
            x = column * pitch
            matrix.insert(db.CellInstArray(matrix_layout.cell(left).cell_index(), db.Trans(x, y)))
            target = (db.Trans(db.Trans.M90, x + widths[left] + widths[right], y) if mirrored
                      else db.Trans(x + widths[left], y))
            matrix.insert(db.CellInstArray(matrix_layout.cell(right).cell_index(), target))
            lateral += 1
        row += 1
    for left, right in itertools.product(cells, repeat=2):
        y = row * 100000
        x = 2 * pitch
        matrix.insert(db.CellInstArray(matrix_layout.cell(left).cell_index(), db.Trans(x, y)))
        matrix.insert(db.CellInstArray(matrix_layout.cell(right).cell_index(),
                                       db.Trans(db.Trans.M0, x, y + 54000)))
        row += 1
    # Abutment alone misses narrow filler gaps: old well steps and oversized
    # channel implants were legal at zero gap but failed with FILLX1/2.
    fill_gaps = 0
    for name, filler in itertools.product(cells, fill):
        y = row * 100000
        for column, mirrors in enumerate(((False, True), (True, False))):
            x = column * pitch
            for index, master in enumerate((filler, name, filler, name, filler)):
                mirrored = mirrors[index // 2] if index in (1, 3) else False
                target = (db.Trans(db.Trans.M90, x + widths[master], y) if mirrored
                          else db.Trans(x, y))
                matrix.insert(db.CellInstArray(matrix_layout.cell(master).cell_index(), target))
                x += widths[master]
            fill_gaps += 1
        row += 1
    matrix_gds = out / "row_matrix.gds"
    matrix_layout.write(str(matrix_gds))
    row_checks = {}
    for kind, deck in (("drc", DRC_DECK), ("antenna", ANT_DECK)):
        report = out / ("row_matrix_%s.lyrdb" % kind)
        completed = run(["klayout", "-b", "-r", deck, "-rd", "gdsfile=" + str(matrix_gds),
                         "-rd", "topcell=SC9T_ROW_MATRIX", "-rd", "resultsfile=" + str(report)],
                        out / ("row_matrix_%s.log" % kind))
        items, categories = drc_items(report)
        row_checks[kind] = {"passed": completed.returncode == 0 and items == 0,
                            "returncode": completed.returncode,
                            "items": items, "categories": categories}

    # Functional gate. Drain-extracted netlists are simulated for every logic
    # cell: a DC truth table for combinational cells and a clocked/level
    # protocol for the stateful ones. Physical checks alone cannot see an
    # inverting latch or a DFF that never captures, which is exactly what an
    # earlier ledger revision reported as PASS.
    def verify_function(name):
        netlist = Path(results["lvs"][name]["netlist"])
        directory = out / "function" / name
        try:
            result = verify_sc_9t.functional_simulation(netlist, specs_by_name[name], directory)
        except Exception as error:                  # noqa: BLE001 - reported, not hidden
            result = {"passed": False, "error": "%s: %s" % (type(error).__name__, error)}
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "result.json").write_text(json.dumps(result, indent=2) + "\n")
        print("function %s %s" % (name, "PASS" if result.get("passed") else "FAIL"), flush=True)
        return name, result

    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        function = dict(pool.map(verify_function, logic))
    function_failures = sorted(name for name in logic if not function[name].get("passed"))

    lvs_failures = sorted(name for name in logic if not results["lvs"][name]["passed"])
    drc_failures = sorted(name for name in cells if not results["drc"][name]["passed"])
    antenna_failures = sorted(name for name in cells if not results["antenna"][name]["passed"])
    row_failures = [kind for kind, result in row_checks.items() if not result["passed"]]
    size_mismatches = sorted(name for name in cells if not geometry[name]["size_matches_lef"])
    status = ("PHYSICAL_VERIFIED_NOT_CHARACTERIZED"
              if not (lvs_failures or drc_failures or antenna_failures or size_mismatches
                      or row_failures or function_failures)
              else "CHECKS_FAILING")
    ledger = {
        "status": status,
        "date": str(date.today()),
        "library": LIBRARY,
        "generated_by": "tools/sc9t_ledger.py",
        "evidence_directory": str(out),
        "input_sha256": {str(path.relative_to(library)): hashlib.sha256(path.read_bytes()).hexdigest()
                         for path in (gds, lef, cdl, library / "manifest.json")},
        "cells": cells,
        "logic_cells": len(logic),
        "fill_cells": len(fill),
        "checks": {
            "drc_single": "PASS %d/%d" % (len(cells) - len(drc_failures), len(cells)),
            "antenna_single": "PASS %d/%d" % (len(cells) - len(antenna_failures), len(cells)),
            "row_matrix": {"lateral_pairs": lateral, "stacked_pairs": len(cells) ** 2,
                           "filled_gap_cases": fill_gaps,
                           "orientations": ["R0/R0", "R0/MY", "R0/MX stacked"],
                           **row_checks},
            "klayout_lvs": "PASS %d/%d" % (len(logic) - len(lvs_failures), len(logic)),
            "size_vs_lef": "PASS %d/%d" % (len(cells) - len(size_mismatches), len(cells)),
            "function": "PASS %d/%d" % (len(logic) - len(function_failures), len(logic)),
        },
        "failures": {"drc": drc_failures, "antenna": antenna_failures, "lvs": lvs_failures,
                     "row_matrix": row_failures, "function": function_failures,
                     "size_mismatch": size_mismatches},
        "geometry": geometry,
        "limits": [
            "Physical and functional gate only; no signoff timing, corners, PEX or vendor signoff.",
            "Magic/Netgen is not part of this gate; run verify_magic_extraction.py per cell.",
            "Cell names collide with the vendor 12T library.",
        ],
    }
    (out / "check_results.json").write_text(json.dumps(
        {**results, "row_matrix": row_checks, "function": function}, indent=2) + "\n")
    evidence = out / "verification.json"
    evidence.write_text(json.dumps(ledger, indent=2) + "\n")
    if args.write_ledger:
        (library / "verification.json").write_text(json.dumps(ledger, indent=2) + "\n")
    print(json.dumps({"status": status, "failures": ledger["failures"],
                      "row_matrix": row_checks, "evidence": str(evidence)}, indent=2))
    return 0 if status == "PHYSICAL_VERIFIED_NOT_CHARACTERIZED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
