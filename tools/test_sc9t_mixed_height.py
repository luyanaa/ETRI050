#!/usr/bin/env python3
"""Mixed-height 9T/18T placement smoke test.

Builds a geometry-only 18T frame plus two 9T frames in a two-row stack and
runs the KLayout DRC deck. This is not a DFF implementation and does not prove
detailed routing; it proves the row/frame/LEF contract that an 18T DFF or
double-height fill will use:

    VSS(0) -- 9T row 0 -- VDD(27) -- mirrored 9T row 1 -- VSS(54)

The 18T cell spans both rows and shares the middle VDD rail. Its VSS pin has
two disjoint rails, matching the outer VSS rails of the row pair.
"""
from __future__ import annotations
import argparse
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    import klayout.db as db
except ImportError:
    import pya as db

from sc9t_geometry import HEIGHT, frame, frame18t
from gen_sc_9t import lef_view

ROOT = Path(__file__).resolve().parents[1]


def run_drc(gds, top, report):
    report.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run([
        "klayout", "-b", "-r", str(ROOT / "libs.tech/klayout/etri_05um_converted_final.drc"),
        "-rd", "gdsfile=" + str(gds), "-rd", "topcell=" + top,
        "-rd", "resultsfile=" + str(report),
    ], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    items = []
    if report.is_file():
        items = ET.parse(report).getroot().findall(".//items/item")
    return {"passed": result.returncode == 0 and report.is_file() and not items,
            "violations": len(items),
            "categories": [item.findtext("category") for item in items],
            "log": result.stdout, "report": str(report)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "build/sc9t-mixed")
    args = parser.parse_args()
    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)

    layout = db.Layout()
    layout.dbu = .001
    fill9, _ = frame(layout, "FILL9", 6.4)
    fill18, spec18 = frame18t(layout, "FILL18", 6.4)
    top = layout.create_cell("MIXED")
    top.insert(db.CellInstArray(fill18.cell_index(), db.Trans(0, 0)))
    top.insert(db.CellInstArray(fill9.cell_index(), db.Trans(6400, 0)))
    top.insert(db.CellInstArray(fill9.cell_index(), db.Trans(db.Trans.M0, 6400, 54000)))
    gds = out / "mixed.gds"
    layout.write(str(gds))

    lef = out / "FILL18.lef"
    lef.write_text(lef_view(layout, [spec18]))

    drc = run_drc(gds, "MIXED", out / "drc.lyrdb")
    summary = {"status": "PASS" if drc["passed"] else "FAIL",
               "top": "MIXED", "row_height_um": HEIGHT, "double_height_um": 2 * HEIGHT,
               "drc": drc,
               "gds": str(gds), "lef": str(lef)}
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"status": summary["status"], "drc_violations": drc["violations"],
                      "summary": str(out / "summary.json")}))
    return 0 if summary["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
