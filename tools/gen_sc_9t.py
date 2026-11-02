#!/usr/bin/env python3
"""Generate ETRI050 experimental 9T cells and consistent physical/logic views.

This does not characterize timing or certify a layout. Run verify_sc_9t.py
against the candidate directory before installing its views in libs.ref.

The LEF abstraction follows the vendor 12T cells:
  * every pin exposes its real connected routing metal, not only an M1 window;
  * CONT/VIA1/VIA2 keepouts preserve canonical cut-to-cut spacing;
  * only non-pin internal metal is an OBS.
The previous generator marked all non-pin M1 as OBS and omitted VIA1 keepouts;
that is not routable.
"""
from __future__ import annotations
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import re

try:  # nix-shell / python with the KLayout module
    import klayout.db as db
except ImportError:  # KLayout's embedded Python
    import pya as db

from sc9t_geometry import HEIGHT, SITE, LAYERS, frame, rect, polygon, pin, contact

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = "ETRI050_gen_sc_9t"
METAL_SPACING = {"MET1": 0.8, "MET2": 1.2, "MET3": 1.0}


def build_inverter(layout):
    cell, spec = frame(layout, "INVX1", 6.4, target_width=6.4)
    for coords in ((.7, 1.9, 5.7, 4.9), (.7, 18.1, 5.7, 24.1)):
        rect(layout, cell, "ACT", *coords)
    rect(layout, cell, "NSD", -.3, 1.4, 6.7, 5.4)
    rect(layout, cell, "PSD", -.3, 17.6, 6.7, 24.6)
    polygon(layout, cell, "POLY1", [(2.95, 1.4), (2.95, 12), (.9, 12),
            (.9, 13.6), (2.95, 13.6), (2.95, 24.6), (3.45, 24.6), (3.45, 1.4)])
    contact(layout, cell, 1.7, 12.8, metal=False)
    for x in (1.85, 4.9):
        for y in (2.8, 4.0, 18.9, 20.1, 21.3):
            contact(layout, cell, x, y, metal=False)
    # VDD/VSS straps belong to their pin nets. Exposing the full strap matches
    # the vendor 12T LEF and gives the router the whole net, not a small pad.
    for name, strap in (("VDD", (.95, 18, 2.75, 26)),
                        ("VSS", (.95, 1, 2.75, 4.9))):
        rect(layout, cell, "MET1", *strap)
        spec.pins[name].rects.append(strap)
    pin(layout, cell, spec, "A", "INPUT", "MET1", [(.6, 10, 2.6, 13.7)])
    pin(layout, cell, spec, "Y", "OUTPUT", "MET1", [(4, 1.9, 5.8, 22.4)])
    spec.cdl = (".SUBCKT INVX1 A Y VDD VSS\n"
                "MN Y A VSS VSS nmos4 W=3u L=0.5u\n"
                "MP Y A VDD VDD pmos4 W=6u L=0.5u\n.ENDS INVX1\n")
    spec.verilog = "module INVX1(input A, output Y); assign Y = ~A; endmodule\n"
    spec.notes = [
        "VDD/VSS/Y straps are LEF pins; only internal M1 becomes OBS.",
        "No 0/0 CHIPBOUNDARY; the cell carries 235 only.",
        "VDD rail/tap/NWELL use the vendor 12T boundary convention for MX rows.",
    ]
    return spec


def number(value):
    return format(value, ".9g")


def connected_pin_metal(layout, cell, port):
    """Trace a declared pin through real routing metal and via cuts."""
    metals = {}
    for name in ("MET1", "MET2", "MET3"):
        index = layout.find_layer(LAYERS[name], 0)
        metals[name] = (db.Region(cell.begin_shapes_rec(index)).merged()
                        if index is not None else db.Region())
    seed = db.Region()
    for coords in port.rects:
        seed.insert(db.Box(*(round(value * 1000) for value in coords)))
    reached = {name: db.Region() for name in metals}
    reached[port.layer] = metals[port.layer].interacting(seed)
    links = []
    for lower, cut, upper in (("MET1", "VIA1", "MET2"), ("MET2", "VIA2", "MET3")):
        index = layout.find_layer(LAYERS[cut], 0)
        cuts = db.Region(cell.begin_shapes_rec(index)) if index is not None else db.Region()
        links.append((lower, cuts, upper))
    while True:
        before = tuple(reached[name].area() for name in metals)
        for lower, cuts, upper in links:
            reached[upper] = (reached[upper] |
                              metals[upper].interacting(cuts.interacting(reached[lower]))).merged()
            reached[lower] = (reached[lower] |
                              metals[lower].interacting(cuts.interacting(reached[upper]))).merged()
        if tuple(reached[name].area() for name in metals) == before:
            return reached


def add_pin_landings(layout, specs):
    """Provide on-grid access without moving devices or existing conductors.

    Existing upper-metal signal conductors are exposed directly by lef_view.
    Prefer a clear M1 landing. Where a contact blocks the M1 track, use a
    canonical via and a short M2 escape on the vertical routing grid instead.
    Every addition is checked against actual other-net metal and fixed cuts.
    """
    for spec in specs:
        cell = layout.cell(spec.name)
        for name, port in spec.pins.items():
            if name in ("VDD", "VSS"):
                continue
            owned = connected_pin_metal(layout, cell, port)
            if not owned["MET2"].is_empty() or not owned["MET3"].is_empty():
                continue
            metals = {}
            for metal in ("MET1", "MET2"):
                index = layout.layer(LAYERS[metal], 0)
                metals[metal] = db.Region(cell.begin_shapes_rec(index)).merged()
            obstacles = metals["MET1"] - owned["MET1"]
            contacts = db.Region(cell.begin_shapes_rec(layout.layer(LAYERS["CONT"], 0)))
            cuts = db.Region(cell.begin_shapes_rec(layout.layer(LAYERS["VIA1"], 0)))
            bounds = owned["MET1"].bbox()
            centre = sum((port.rects[0][0], port.rects[0][2])) * 500
            points = [(1600 + 3200 * k, 1500 + 3000 * j)
                      for k in range(round(spec.width / 3.2)) for j in range(1, 8)
                      if bounds.left - 1000 <= 1600 + 3200 * k <= bounds.right + 1000]
            points.sort(key=lambda point: abs(point[0] - centre) + abs(point[1] - 13500))
            for x, y in points:
                pad = db.Region(db.Box(x - 1000, y - 1000, x + 1000, y + 1000))
                cut = db.Region(db.Box(x - 400, y - 400, x + 400, y + 400))
                if (pad & owned["MET1"]).is_empty():
                    continue
                if not (pad.sized(1000) & obstacles).is_empty():
                    continue
                if not (pad.sized(1200) & metals["MET2"]).is_empty():
                    continue
                if not (cut.sized(600) & contacts).is_empty():
                    continue
                if not (cut.sized(800) & cuts).is_empty():
                    continue
                cell.shapes(layout.layer(LAYERS["MET1"], 0)).insert(pad)
                break
            else:
                # Input CONTs at y=10.8 can leave no legal M1-track access.
                # A via at y=12.1 clears those contacts; the vertical pin can
                # then escape to either neighbouring MET3 track in MX/R0.
                fixed_via2 = db.Region(cell.begin_shapes_rec(layout.layer(LAYERS["VIA2"], 0)))
                candidates = [(1600 + 3200 * k, y)
                              for k in range(round(spec.width / 3.2))
                              for y in range(max(2000, bounds.bottom - 900),
                                             min(25000, bounds.top + 1000), 100)]
                candidates.sort(key=lambda point: abs(point[0] - centre) + abs(point[1] - 12100))
                placed = False
                for x, y in candidates:
                    pad = db.Region(db.Box(x - 1000, y - 1000, x + 1000, y + 1000))
                    cut = db.Region(db.Box(x - 400, y - 400, x + 400, y + 400))
                    if (pad & owned["MET1"]).is_empty():
                        continue
                    if not (pad.sized(800) & obstacles).is_empty():
                        continue
                    if not (cut.sized(600) & (contacts | fixed_via2)).is_empty():
                        continue
                    if not (cut.sized(800) & cuts).is_empty():
                        continue
                    for low, high in ((y - 5100, y + 1000), (y - 1000, y + 5100)):
                        escape = db.Region(db.Box(x - 1000, low, x + 1000, high))
                        if low < 1000 or high > round(spec.height * 1000) - 1000:
                            continue
                        if not (escape.sized(1200) & metals["MET2"]).is_empty():
                            continue
                        cell.shapes(layout.layer(LAYERS["MET1"], 0)).insert(pad)
                        cell.shapes(layout.layer(LAYERS["VIA1"], 0)).insert(cut)
                        cell.shapes(layout.layer(LAYERS["MET2"], 0)).insert(escape)
                        placed = True
                        break
                    if placed:
                        break


def lef_view(layout, specs):
    lines = ["VERSION 5.8 ;", 'BUSBITCHARS "[]" ;', 'DIVIDERCHAR "/" ;',
             "UNITS", "  DATABASE MICRONS 1000 ;", "END UNITS", "MANUFACTURINGGRID 0.01 ;"]
    for spec in specs:
        cell = layout.cell(spec.name)
        lines += ["", "MACRO " + spec.name, "  CLASS CORE ;", "  ORIGIN 0 0 ;",
                  "  FOREIGN %s 0 0 ;" % spec.name,
                  "  SIZE %s BY %s ;" % (number(spec.width), number(spec.height)),
                  "  SYMMETRY X Y ;",
                  "  SITE %s ;" % ("core" if spec.height <= HEIGHT else "core18")]
        pin_regions = {}
        for name, port in spec.pins.items():
            lines += ["  PIN " + name, "    DIRECTION " + port.direction + " ;",
                      "    USE " + ({"VDD": "POWER", "VSS": "GROUND"}.get(name, "SIGNAL")) + " ;"]
            if name in ("VDD", "VSS"):
                lines += ["    SHAPE ABUTMENT ;"]
            lines += ["    PORT"]
            connected = (connected_pin_metal(layout, cell, port) if name not in ("VDD", "VSS")
                         else {port.layer: db.Region([
                             db.Box(*(round(value * 1000) for value in coords))
                             for coords in port.rects])})
            for metal, geometry in connected.items():
                if geometry.is_empty():
                    continue
                lines += ["      LAYER " + metal + " ;"]
                pin_regions[metal] = pin_regions.get(metal, db.Region()) | geometry
                for shape in geometry.decompose_trapezoids_to_region().each():
                    box = shape.bbox()
                    if shape.area() != box.area():
                        raise ValueError("%s.%s has non-rectangular pin metal" % (spec.name, name))
                    lines += ["        RECT " + " ".join(number(value * layout.dbu)
                              for value in (box.left, box.bottom, box.right, box.top)) + " ;"]
            lines += ["    END", "  END " + name]

        obstruction_lines = []
        # Vendor 12T convention: every CONT is a VIA1 spacing obstruction.
        cont_index = layout.find_layer(LAYERS["CONT"], 0)
        if cont_index is not None:
            contacts = db.Region(cell.begin_shapes_rec(cont_index))
            if not contacts.is_empty():
                obstruction_lines += ["    LAYER VIA1 SPACING 0.6 ;"]
                for shape in contacts.each():
                    b = shape.bbox()
                    obstruction_lines.append("      RECT " + " ".join(
                        number(value * layout.dbu)
                        for value in (b.left, b.bottom, b.right, b.top)) + " ;")
        # Existing internal cuts also constrain new router vias. Metal OBS
        # alone does not prevent overlapping two cuts on the same signal net.
        for cut in ("VIA1", "VIA2"):
            index = layout.find_layer(LAYERS[cut], 0)
            if index is None:
                continue
            shapes = db.Region(cell.begin_shapes_rec(index))
            if shapes.is_empty():
                continue
            for blocked, spacing in ((cut, 0.8), ("VIA2" if cut == "VIA1" else "VIA1", 0.6)):
                obstruction_lines += ["    LAYER %s SPACING %s ;" % (blocked, number(spacing))]
                for shape in shapes.each():
                    b = shape.bbox()
                    obstruction_lines.append("      RECT " + " ".join(
                        number(value * layout.dbu)
                        for value in (b.left, b.bottom, b.right, b.top)) + " ;")


        # Remaining routing metal is an internal net; only that becomes OBS.
        for metal in ("MET1", "MET2", "MET3"):
            index = layout.find_layer(LAYERS[metal], 0)
            if index is None:
                continue
            geometry = db.Region(cell.begin_shapes_rec(index))
            obstruction = geometry - pin_regions.get(metal, db.Region())
            if obstruction.is_empty():
                continue
            obstruction_lines += ["    LAYER %s SPACING %s ;" %
                                  (metal, number(METAL_SPACING[metal]))]
            for shape in obstruction.decompose_trapezoids_to_region().each():
                coords = [number(point.x * layout.dbu) + " " + number(point.y * layout.dbu)
                          for point in shape.each_point_hull()]
                obstruction_lines.append("      POLYGON " + " ".join(coords) + " ;")
        if obstruction_lines:
            lines += ["  OBS"] + obstruction_lines + ["  END"]
        lines += ["END " + spec.name]
    return "\n".join(lines + ["", "END LIBRARY", ""])


def publish_pin_metal(layout, specs):
    """Expose exact connected pin metal, not an arbitrary clipped pin window.

    Metal belonging to a signal pin must not also become that pin's own OBS.
    Decompose the actual conductor into rectangles; bounding boxes would
    incorrectly expose empty gaps or metal belonging to a neighbouring net.
    """
    for spec in specs:
        cell = layout.cell(spec.name)
        if cell is None:
            continue
        metals = {}
        published = {}
        for name, port in spec.pins.items():
            if name in ("VDD", "VSS"):
                continue
            if port.layer not in metals:
                index = layout.layer(LAYERS[port.layer], 0)
                metals[port.layer] = db.Region(cell.begin_shapes_rec(index)).merged()
            seed = db.Region()
            for coords in port.rects:
                seed.insert(db.Box(*(round(value * 1000) for value in coords)))
            conductor = metals[port.layer].interacting(seed)
            if conductor.is_empty():
                raise ValueError("%s.%s has no drawn %s pin metal" %
                                 (spec.name, name, port.layer))
            for other, (layer, region) in published.items():
                if layer == port.layer and not (region & conductor).is_empty():
                    raise ValueError("%s pins %s and %s share routing metal" %
                                     (spec.name, other, name))
            rects = []
            for polygon in conductor.decompose_trapezoids_to_region().each():
                box = polygon.bbox()
                if polygon.area() != box.area():
                    raise ValueError("%s.%s pin metal is not orthogonal" % (spec.name, name))
                rects.append(tuple(value * layout.dbu for value in
                                   (box.left, box.bottom, box.right, box.top)))
            port.rects = rects
            published[name] = (port.layer, conductor)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, default=ROOT)
    args = parser.parse_args()
    args.source_root = args.source_root.resolve()
    from sc9t_combinational import build_cells as build_combinational
    from sc9t_sequential import build_cells as build_sequential
    layout = db.Layout()
    layout.dbu = .001
    specs = [build_inverter(layout)]
    specs += build_combinational(layout, args.source_root)
    specs += build_sequential(layout, args.source_root)
    add_pin_landings(layout, specs)
    publish_pin_metal(layout, specs)
    if len({spec.name for spec in specs}) != len(specs):
        raise ValueError("duplicate generated cell names")
    out = args.output_dir.resolve()
    for directory in ("gds", "lef", "cdl", "verilog"):
        (out / directory).mkdir(parents=True, exist_ok=True)
    save_options = db.SaveLayoutOptions()
    save_options.gds2_write_timestamps = False
    layout.write(str(out / "gds" / (LIBRARY + ".gds")), save_options)
    (out / "lef" / (LIBRARY + ".lef")).write_text(lef_view(layout, specs))
    tech_source = args.source_root / "libs.ref/ETRI050_fd_sc_12t/lef/ETRI050_fd_sc_12t_tech.lef"
    technology = tech_source.read_text()
    technology, replaced = re.subn(r"SIZE\s+3\.2\s+BY\s+36\s*;", "SIZE 3.2 BY 27 ;", technology)
    if replaced != 1:
        raise ValueError("vendor technology LEF site definition not recognized")
    if "SITE core18" not in technology:
        technology = technology.replace(
            "END LIBRARY",
            "SITE core18\n  CLASS CORE ;\n  SYMMETRY Y ;\n  SIZE 3.2 BY 54 ;\nEND core18\n\nEND LIBRARY")
    # Route only between metal layers, using physically legal explicit vias.
    technology = re.sub(r"VIARULE V01\b.*?END V01\s*", "", technology, flags=re.S)
    technology, cut_rules = re.subn(
        r"(LAYER VIA2\n\s+TYPE CUT ;\n)",
        r"\1  SPACING 0.6 LAYER VIA1 ;\n", technology)
    if cut_rules != 1:
        raise ValueError("VIA2 cut-layer spacing definition not recognized")
    defaults = []
    for name, lower, cut, upper in (("V12", "MET1", "VIA1", "MET2"),
                                    ("V23", "MET2", "VIA2", "MET3")):
        defaults += ["VIA %s DEFAULT" % name,
                     "  LAYER %s ;" % lower, "    RECT -1.0 -1.0 1.0 1.0 ;",
                     "  LAYER %s ;" % cut, "    RECT -0.4 -0.4 0.4 0.4 ;",
                     "  LAYER %s ;" % upper, "    RECT -1.0 -1.0 1.0 1.0 ;",
                     "END %s" % name, ""]
    technology = technology.replace("NONDEFAULTRULE", "\n".join(defaults) + "\nNONDEFAULTRULE", 1)
    (out / "lef" / (LIBRARY + "_tech.lef")).write_text(technology)
    (out / "cdl" / (LIBRARY + ".cdl")).write_text(
        "* ETRI050 9T intended transistor circuits; no timing characterization.\n\n" +
        "\n".join(spec.cdl.strip() + "\n" for spec in specs))
    (out / "verilog" / (LIBRARY + ".v")).write_text(
        "// Functional models only. No Liberty/timing view is implied.\n\n" +
        "\n".join(spec.verilog.strip() + "\n" for spec in specs))
    script = Path(__file__).resolve()
    source_files = [script, script.with_name("sc9t_geometry.py"),
                    script.with_name("sc9t_combinational.py"),
                    script.with_name("sc9t_sequential.py"), tech_source]
    manifest = {"status": "CANDIDATE_NOT_VERIFIED", "library": LIBRARY,
                "height_um": HEIGHT, "site_um": SITE,
                "cells": [asdict(spec) for spec in specs],
                "source_sha256": {str(path.relative_to(args.source_root)): hashlib.sha256(path.read_bytes()).hexdigest()
                                  for path in source_files}}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({"candidate": str(out), "cells": [spec.name for spec in specs]}))


if __name__ == "__main__":
    main()
