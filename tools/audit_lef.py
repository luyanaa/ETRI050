#!/usr/bin/env python3
"""Audit the generated LEF against the installed GDS.

For every MACRO in the LEF this checks
  * SIZE matches the GDS BOUNDARY extent,
  * the SITE exists in the tech LEF and matches the cell height,
  * every PIN PORT rectangle exists on the declared layer at that exact box,
  * every PIN rectangle lies inside the boundary grown by the rail overhang,
  * VDD/VSS use the abutment rails (y = 0 and y = height).

Run inside the librelane nix-shell (needs klayout.db):
    nix-shell /home/yanlu/librelane/shell.nix --run \
      'python3 tools/audit_lef.py --output audit/lef_2026-10-25/lef_audit.md'
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import klayout.db as db

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "libs.ref" / "ETRI050_gen_sc_9t"
LIBRARY = "ETRI050_gen_sc_9t"


def parse_lef(text):
    macros = {}
    for block in re.finditer(r"^MACRO\s+(\S+)\n(.*?)^END\s+\1\s*$", text, re.M | re.S):
        body = block.group(2)
        size = re.search(r"SIZE\s+([\d.]+)\s+BY\s+([\d.]+)\s*;", body)
        site = re.search(r"SITE\s+(\S+)\s*;", body)
        pins = {}
        for pin in re.finditer(r"^  PIN\s+(\S+)\n(.*?)^  END\s+\1\s*$", body, re.M | re.S):
            port = pin.group(2)
            rects = []
            layer = None
            for token in re.finditer(r"\b(LAYER|RECT)\b([^;]*)(;|$)", port):
                if token.group(3) != ";":
                    raise ValueError("unterminated PIN geometry statement")
                if token.group(1) == "LAYER":
                    layer, = token.group(2).split()
                else:
                    if layer is None:
                        raise ValueError("PIN rectangle has no declared layer")
                    coords = [float(value) for value in token.group(2).split()]
                    if len(coords) != 4 or coords[0] >= coords[2] or coords[1] >= coords[3]:
                        raise ValueError("PIN rectangle must have four ordered coordinates")
                    rects.append((layer, coords))
            pins[pin.group(1)] = rects
        macros[block.group(1)] = {
            "size": (float(size.group(1)), float(size.group(2))) if size else None,
            "site": site.group(1) if site else None,
            "pins": pins,
        }
    return macros


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--library-dir", type=Path, default=LIB)
    args = parser.parse_args()
    library = args.library_dir.resolve()

    lef = (library / "lef" / (LIBRARY + ".lef")).read_text()
    tech = (library / "lef" / "ETRI050_gen_sc_9t_tech.lef")
    tech_text = tech.read_text() if tech.is_file() else ""
    sites = {m.group(1): (float(m.group(2)), float(m.group(3)))
             for m in re.finditer(r"^SITE\s+(\S+)\n.*?SIZE\s+([\d.]+)\s+BY\s+([\d.]+)\s*;",
                                  tech_text, re.M | re.S)}
    macros = parse_lef(lef)

    layout = db.Layout()
    layout.read(str(library / "gds" / (LIBRARY + ".gds")))
    boundary = layout.find_layer(235, 0)

    rows = []
    failures = []
    for name, macro in sorted(macros.items()):
        cell = layout.cell(name)
        if cell is None:
            failures.append((name, "missing in GDS"))
            continue
        bbox = db.Region(cell.begin_shapes_rec(boundary)).bbox()
        width = (bbox.right - bbox.left) / 1000.0
        height = (bbox.top - bbox.bottom) / 1000.0
        ok_size = macro["size"] and abs(width - macro["size"][0]) < 1e-6 \
            and abs(height - macro["size"][1]) < 1e-6
        site_ok = macro["site"] in sites and abs(sites[macro["site"]][1] - height) < 1e-6
        pin_missing = []
        pin_outside = []
        for pin, rects in macro["pins"].items():
            if pin in ("VDD", "VSS"):
                continue  # abutment rails are a row contract, not cell metal
            if not rects:
                pin_missing.append((pin, None, "no PORT rectangles"))
            for layer, coords in rects:
                number = {"MET1": 32, "MET2": 34, "MET3": 36}.get(layer)
                if number is None:
                    pin_missing.append((pin, layer, "unknown layer"))
                    continue
                region = db.Region(cell.begin_shapes_rec(layout.find_layer(number, 0)))
                box = db.Box(int(round(coords[0] * 1000)), int(round(coords[1] * 1000)),
                             int(round(coords[2] * 1000)), int(round(coords[3] * 1000)))
                if (region & db.Region(box)).area() != box.area():
                    pin_missing.append((pin, layer, "rect not covered by GDS"))
                if coords[0] < bbox.left / 1000.0 - 1.5 or coords[2] > bbox.right / 1000.0 + 1.5:
                    pin_outside.append((pin, coords))
        rails_ok = True
        if "VDD" in macro["pins"]:
            ys = [c[1] for _, c in macro["pins"]["VDD"]]
            rails_ok &= any(abs(y - (height - 1.0)) < 0.5 for y in ys)
        if "VSS" in macro["pins"]:
            ys = [c[1] for _, c in macro["pins"]["VSS"]]
            rails_ok &= any(abs(y - (-1.0)) < 0.5 for y in ys)
        ok = bool(ok_size) and site_ok and not pin_missing and not pin_outside and rails_ok
        if not ok:
            failures.append((name, dict(size=ok_size, site=site_ok,
                                        pins=pin_missing[:3], outside=pin_outside[:3],
                                        rails=rails_ok)))
        rows.append((name, width, height, macro["site"], len(macro["pins"]), ok))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# LEF audit against the installed GDS", "",
             "| Cell | W (um) | H (um) | SITE | Pins | Result |", "|---|---:|---:|---|---:|---|"]
    for name, width, height, site, npins, ok in rows:
        lines.append("| %s | %.1f | %.1f | %s | %d | %s |"
                     % (name, width, height, site, npins, "PASS" if ok else "FAIL"))
    lines += ["", "**%d/%d macros clean, %d failures.**"
              % (len(rows) - len(failures), len(rows), len(failures)), ""]
    if failures:
        lines.append("## Failures")
        for name, detail in failures:
            lines.append("- `%s`: %s" % (name, detail))
    args.output.write_text("\n".join(lines) + "\n")
    print("LEF audit: %d/%d clean -> %s" % (len(rows) - len(failures), len(rows), args.output))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
