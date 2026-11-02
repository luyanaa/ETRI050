#!/usr/bin/env python3
"""Measure 9T geometry and route a deterministic all-cell signal fixture.

This is a placement/pin-access/routing experiment, not a timed or powered
block. No Liberty is used; connectivity is built directly from the LEF pins.
Run in the LibreLane nix-shell. Compare libraries using the same core and
technology LEF. Power pins are connected logically but no PDN is generated.
"""
from __future__ import annotations

import argparse
import hashlib
from collections import Counter
import json
from pathlib import Path
import re
import subprocess

import klayout.db as db
import verify_sc_9t

LIBRARY = "ETRI050_gen_sc_9t"


def geometry(library, specs):
    layout = db.Layout()
    gds = library / "gds" / (LIBRARY + ".gds")
    layout.read(str(gds))
    cells = {}
    for spec in specs:
        cell = layout.cell(spec["name"])
        result = {"width_um": spec["width"], "area_um2": spec["width"] * spec["height"]}
        for name, number in (("MET1", 32), ("MET2", 34), ("MET3", 36),
                             ("VIA1", 33), ("VIA2", 35)):
            index = layout.find_layer(number, 0)
            region = db.Region(cell.begin_shapes_rec(index)).merged() if index is not None else db.Region()
            result[name + ("_cuts" if name.startswith("VIA") else "_um2")] = (
                region.count() if name.startswith("VIA") else round(region.area() * layout.dbu ** 2, 6))
        cells[spec["name"]] = result
    return cells, hashlib.sha256(gds.read_bytes()).hexdigest()


def build_script(library, specs, tech, out, copies):
    """Emit an OpenDB fixture without inventing timing cells or synthesis data."""
    code = ["import odb, json", "db = odb.dbDatabase.create()",
            "odb.read_lef(db, %r)" % str(tech),
            "odb.read_lef(db, %r)" % str(library / "lef" / (LIBRARY + ".lef")),
            "chip = odb.dbChip.create(db, db.getTech())",
            "block = odb.dbBlock.create(chip, 'sc9t_route')", "block.setDefUnits(1000)",
            "nets = {}", "def net(name):",
            "    if name not in nets: nets[name] = odb.dbNet.create(block, name)",
            "    return nets[name]",
            "for name, kind in (('VDD', 'POWER'), ('VSS', 'GROUND')):",
            "    net(name).setSigType(kind)",
            "    net(name).setSpecial()"]
    records = [(copy, spec) for copy in range(copies)
               for spec in sorted(specs, key=lambda item: item["name"])
               if not spec.get("physical_only")]
    outputs = [(i, p) for i, (_, spec) in enumerate(records)
               for p, info in sorted(spec["pins"].items()) if info["direction"] == "OUTPUT"]
    inputs = [(i, p) for i, (_, spec) in enumerate(records)
              for p, info in sorted(spec["pins"].items())
              if info["direction"] == "INPUT" and p not in ("VDD", "VSS")]
    # Give every output a real load; otherwise an unroutable unused pin can
    # disappear from the routing experiment. Match distinct input terminals
    # with a fixed, geometry-independent permutation.
    available = set(range(len(inputs)))
    drivers = {}
    for source_index, (source_i, source_pin) in enumerate(outputs):
        start = (source_index * 17 + 11) % len(inputs)
        slot = next((index for offset in range(len(inputs))
                     if (index := (start + offset) % len(inputs)) in available
                     and inputs[index][0] != source_i), None)
        if slot is None:
            raise ValueError("fixture has insufficient distinct input loads")
        available.remove(slot)
        drivers[inputs[slot]] = "out_%d_%s" % (source_i, source_pin)
    for index, terminal in enumerate(inputs):
        drivers.setdefault(terminal, "input_%d" % (index % 8))
    for i in range(8):
        code += ["term = odb.dbBTerm.create(net('input_%d'), 'input_%d')" % (i, i),
                 "term.setIoType('INPUT')"]
    for i, (_, spec) in enumerate(records):
        code += ["inst = odb.dbInst.create(block, db.findMaster(%r), 'u%d')" % (spec["name"], i)]
        for pin, info in sorted(spec["pins"].items()):
            if pin in ("VDD", "VSS"):
                name = pin
            elif info["direction"] == "OUTPUT":
                name = "out_%d_%s" % (i, pin)
            else:
                name = drivers[i, pin]
            code += ["inst.findITerm(%r).connect(net(%r))" % (pin, name)]
    for i, (source_i, source_pin) in enumerate(outputs[::max(1, len(outputs) // 8)][:8]):
        code += ["term = odb.dbBTerm.create(net(%r), 'output_%d')" %
                 ("out_%d_%s" % (source_i, source_pin), i), "term.setIoType('OUTPUT')"]
    code += ["unloaded = [n.getName() for n in block.getNets()",
             "            if not n.isSpecial() and len(n.getITerms()) + len(n.getBTerms()) < 2]",
             "if unloaded: raise ValueError('unloaded signal pins: %s' % unloaded)"]
    code += ["graph = []", "for inst in block.getInsts():",
             "    for term in inst.getITerms():",
             "        if term.getNet() is not None:",
             "            graph.append((inst.getName(), inst.getMaster().getName(),",
             "                          term.getMTerm().getName(), term.getNet().getName()))",
             "for term in block.getBTerms():",
             "    graph.append(('PORT', term.getName(), str(term.getIoType()), term.getNet().getName()))",
             "with open(%r, 'w') as f: json.dump(sorted(graph), f)" % str(out / "graph.json"),
             "odb.write_db(db, %r)" % str(out / "fixture.odb")]
    return "\n".join(code) + "\n", len(records)


def routed_physical_checks(library, specs, out, expected_instances, expected_fillers):
    """Stream real transistor macros plus routed wires, then run the full deck."""
    cfg = db.LEFDEFReaderConfiguration()
    cfg.lef_files = [str(out / "routing.tech.lef"), str(library / "lef" / (LIBRARY + ".lef"))]
    cfg.macro_layout_files = [str(library / "gds" / (LIBRARY + ".gds"))]
    cfg.macro_resolution_mode = 2
    cfg.dbu = .001
    cfg.create_other_layers = False
    for purpose in ("labels", "lef_labels", "lef_pins", "cell_outlines",
                    "blockages", "placement_blockages", "obstructions", "regions"):
        setattr(cfg, "produce_" + purpose, False)
    for purpose in ("routing", "special_routing", "via_geometry", "pins"):
        setattr(cfg, purpose + "_suffix", "")
        setattr(cfg, purpose + "_datatype", 0)
    mapping = db.LayerMap()
    for name, number in (("MET1", 32), ("VIA1", 33), ("MET2", 34),
                         ("VIA2", 35), ("MET3", 36)):
        mapping.map("%s:%d/0" % (name, number))
    cfg.layer_map = mapping
    options = db.LoadLayoutOptions()
    options.lefdef_config = cfg
    layout = db.Layout()
    layout.read(str(out / "routed.def"), options)
    top = layout.cell("sc9t_route")
    if top is None:
        raise ValueError("routed DEF has no sc9t_route top")
    all_names = {spec["name"] for spec in specs}
    logic_names = {spec["name"] for spec in specs if not spec.get("physical_only")}
    instances = [inst for inst in top.each_inst() if inst.cell.name in all_names]
    logic_count = sum(inst.cell.name in logic_names for inst in instances)
    if logic_count != expected_instances:
        raise ValueError("native logic instance count differs from the fixture")
    filler_count = len(instances) - logic_count
    if filler_count != expected_fillers:
        raise ValueError("native filler count differs from the routed database")
    source = db.Layout()
    source.read(str(library / "gds" / (LIBRARY + ".gds")))
    for name in {inst.cell.name for inst in instances}:
        imported, original = layout.cell(name), source.cell(name)
        for index in source.layer_indexes():
            info = source.get_info(index)
            target = layout.find_layer(info.layer, info.datatype)
            expected = db.Region(original.begin_shapes_rec(index)).merged()
            actual = (db.Region(imported.begin_shapes_rec(target)).merged()
                      if target is not None else db.Region())
            if not (expected ^ actual).is_empty():
                raise ValueError("%s native geometry changed during stream-out" % name)
    gds = out / "routed_full.gds"
    save = db.SaveLayoutOptions()
    save.gds2_write_timestamps = False
    layout.write(str(gds), save)
    drc = verify_sc_9t.drc(gds, top.name, out / "whole_drc")
    antenna = verify_sc_9t.ant(gds, top.name, out / "whole_antenna")
    result = {"native_logic_instances": logic_count,
              "native_filler_instances": len(instances) - logic_count,
              "native_macro_geometry": "IDENTICAL", "gds": str(gds),
              "drc": drc, "antenna": antenna,
              "passed": drc["passed"] and antenna["passed"]}
    (out / "whole_layout_checks.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library-dir", type=Path, required=True)
    parser.add_argument("--tech-lef", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--core-width", type=float, default=512.0)
    parser.add_argument("--rows", type=int, default=10)
    parser.add_argument("--copies", type=int, default=2)
    args = parser.parse_args()
    library, out = args.library_dir.resolve(), args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    specs = json.loads((library / "manifest.json").read_text())["cells"]
    cells, checksum = geometry(library, specs)
    # Shared technology for both candidates; correct explicit via enclosures
    # to the canonical 0.8 cut + 0.6 metal enclosure, not the old 1.2 pad.
    technology = args.tech_lef.read_text()
    technology = re.sub(r"SIZE\s+3\.2\s+BY\s+36\s*;", "SIZE 3.2 BY 27 ;", technology)
    technology = technology.replace("RECT -0.6 -0.6 0.6 0.6 ;", "RECT -1.0 -1.0 1.0 1.0 ;")
    tech = out / "routing.tech.lef"
    via2_layer = re.search(r"^LAYER VIA2\n.*?^END VIA2\s*$", technology, re.M | re.S)
    if via2_layer is None:
        raise ValueError("VIA2 cut-layer spacing definition not recognized")
    if not re.search(r"SPACING\s+0\.6\s+LAYER VIA1\s*;", via2_layer.group()):
        technology = technology[:via2_layer.start()] + via2_layer.group().replace(
            "TYPE CUT ;", "TYPE CUT ;\n  SPACING 0.6 LAYER VIA1 ;", 1
        ) + technology[via2_layer.end():]
    tech.write_text(technology)
    code, instances = build_script(library, specs, tech, out, args.copies)
    (out / "fixture.py").write_text(code)
    build = subprocess.run(["openroad", "-no_init", "-exit", "-python", str(out / "fixture.py")],
                           text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (out / "build.log").write_text(build.stdout)
    result = {"library": str(library), "gds_sha256": checksum, "cells": cells,
              "instances": instances, "core_width_um": args.core_width, "rows": args.rows,
              "limits": ["Signal-only fixture; no PDN, CTS, timing or full-chip signoff.",
                         "Fixed connectivity, core dimensions, tracks and placement settings.",
                         "Canonical 2.0 um via pads used in both runs."],
              "build_returncode": build.returncode}
    result["limits"].append("Rows use native FILLX1-4; logic area/utilization excludes fillers.")
    if build.returncode:
        (out / "comparison.json").write_text(json.dumps(result, indent=2) + "\n")
        print(build.stdout)
        return 1
    result["connectivity_sha256"] = hashlib.sha256((out / "graph.json").read_bytes()).hexdigest()
    graph = json.loads((out / "graph.json").read_text())
    degree = Counter(terminal[3] for terminal in graph)
    result["unloaded_signal_nets"] = sorted(
        name for name, count in degree.items() if name not in ("VDD", "VSS") and count < 2)
    x0, y0 = 19.2, 27.0
    x1, y1 = x0 + args.core_width, y0 + 27 * args.rows
    commands = ["read_db {%s}" % (out / "fixture.odb"),
                "initialize_floorplan -site core -die_area {0 0 %.1f %.1f} -core_area {%.1f %.1f %.1f %.1f}" %
                (x1 + 19.2, y1 + 27, x0, y0, x1, y1),
                "make_tracks MET1 -x_offset 1.5 -x_pitch 3.0 -y_offset 1.5 -y_pitch 3.0",
                "make_tracks MET2 -x_offset 1.6 -x_pitch 3.2 -y_offset 1.6 -y_pitch 3.2",
                "make_tracks MET3 -x_offset 2.0 -x_pitch 3.0 -y_offset 2.0 -y_pitch 3.0",
                "place_pins -hor_layers MET3 -ver_layers MET2",
                "global_placement -density 0.50",
                "detailed_placement",
                "filler_placement {FILLX4 FILLX3 FILLX2 FILLX1}",
                "add_global_connection -net VDD -inst_pattern {.*} -pin_pattern {^VDD$} -power",
                "add_global_connection -net VSS -inst_pattern {.*} -pin_pattern {^VSS$} -ground",
                "global_connect", "check_placement -verbose",
                "set sc9t_fillers 0",
                "foreach inst [[ord::get_db_block] getInsts] {",
                "  if {[string match FILLX* [[$inst getMaster] getName]]} { incr sc9t_fillers }",
                "}", 'puts "SC9T_FILLERS $sc9t_fillers"',
                "write_db {%s}" % (out / "placed.odb"),
                "set_routing_layers -signal MET1-MET3",
                "global_route -allow_congestion -verbose",
                "write_guides {%s}" % (out / "route.guide"),
                "detailed_route -output_drc {%s} -droute_end_iter 20 -verbose 1" % (out / "route.drc"),
                "write_db {%s}" % (out / "routed.odb"),
                "write_def {%s}" % (out / "routed.def"), "exit"]
    (out / "route.tcl").write_text("\n".join(commands) + "\n")
    run = subprocess.run(["openroad", "-no_init", "-exit", "-threads", "4", "-metrics",
                          str(out / "metrics.json"), str(out / "route.tcl")],
                         text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (out / "route.log").write_text(run.stdout)
    result["route_returncode"] = run.returncode
    result["routed_database"] = (out / "routed.odb").is_file()
    result["instance_area_um2"] = args.copies * sum(c["area_um2"] for name, c in cells.items()
        if not next(s for s in specs if s["name"] == name).get("physical_only"))
    result["utilization"] = result["instance_area_um2"] / (args.core_width * 27 * args.rows)
    if (out / "metrics.json").is_file():
        result["openroad_metrics"] = json.loads((out / "metrics.json").read_text())
    result["errors"] = re.findall(r"^.*(?:\[ERROR|\[WARNING.*(?:access|unconnected)).*$", run.stdout, re.M)
    fillers = re.search(r"SC9T_FILLERS (\d+)", run.stdout)
    result["filler_instances"] = int(fillers.group(1)) if fillers else None
    metrics = result.get("openroad_metrics", {})
    overflow = re.findall(
        r"^Total\s+\d+\s+\d+\s+[\d.]+%\s+\d+\s*/\s*\d+\s*/\s*(\d+)\s*$",
        run.stdout, re.M)
    result["global_overflow"] = int(overflow[-1]) if overflow else None
    result["placement_violations"] = metrics.get("design__violations")
    result["detailed_route_violations"] = metrics.get("route__drc_errors")
    result["whole_layout"] = None
    if run.returncode == 0 and result["routed_database"] and result["detailed_route_violations"] == 0:
        try:
            result["whole_layout"] = routed_physical_checks(
                library, specs, out, instances, result["filler_instances"])
        except Exception as error:
            result["whole_layout"] = {"passed": False, "error": str(error)}
    result["passed"] = (run.returncode == 0 and result["routed_database"]
                        and not result["errors"] and not result["unloaded_signal_nets"]
                        and result["global_overflow"] == 0
                        and result["placement_violations"] == 0
                        and result["detailed_route_violations"] == 0
                        and result["filler_instances"] is not None
                        and bool(result["whole_layout"]) and result["whole_layout"]["passed"])
    (out / "comparison.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k not in ("cells", "openroad_metrics")}, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
