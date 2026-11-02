#!/usr/bin/env python3
"""Source-verified Magic device extraction and optional Netgen acceptance.

Magic natively owns device recognition and connectivity. Diode W/L and any
missing P2RES W/L are added only to a separate SPICE view after geometry and
terminal-graph association; existing native resistor dimensions are checked
against vendor POLY2/RES/LVSD/PHRI geometry. Raw Magic .ext/.spice are retained.

Matrix: python3 tools/verify_magic_extraction.py --output-dir build/magic-devices
Generic extraction: python3 tools/verify_magic_extraction.py --gdsfile design.gds \
    --topcell TOP --output-dir build/magic-lvs
Optional generic LVS: add --circuit reference.spice [--circuit-top TOP]
"""

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

try:
    import klayout.db as db
except ImportError as exc:  # pragma: no cover - depends on the PDK environment
    db = None
    KLAYOUT_DB_IMPORT_ERROR = str(exc)
else:
    KLAYOUT_DB_IMPORT_ERROR = None

import verify_device_extraction as common
from verify_netgen import run_netgen_lvs


ROOT = Path(__file__).resolve().parents[1]
TECH = ROOT / "libs.tech/magic/SCN3ME_SUBM.10.ETRI.tech"
FIXTURE_ROOT = ROOT / "libs.ref/ETRI050/diode-fixtures"
MANIFEST_PATH = FIXTURE_ROOT / "manifest.json"
NATIVE_MODELS = {"PDIODE": ("diode", "pdiode"), "NDIODE": ("ndiode", "ndiode")}
P2RES_SHEET_RESISTANCE_OHM_PER_SQUARE = 125.0
P2RES_MODEL = "P2RES"


class MagicExtractionError(RuntimeError):
    """The native Magic graph could not be safely annotated or compared."""


def _resolve_executable(name):
    if "/" in name:
        return str(Path(name).resolve())
    return shutil.which(name) or name


def _magic_quote(value):
    text = str(value)
    if "}" in text:
        raise ValueError("Magic brace-quoted paths/cell names may not contain '}'")
    return "{%s}" % text


def _area_m2(region, layout):
    return float(region.area()) * (float(layout.dbu) * 1.0e-6) ** 2


def _layer_region(layout, cell, layer, recursive=False):
    index = layout.find_layer(layer, 0)
    if index is None:
        return db.Region()
    shapes = cell.begin_shapes_rec(index) if recursive else cell.shapes(index)
    return db.Region(shapes)


def _junction_candidates(layout, cell, model, recursive=False):
    """Return separate DIODE+LVSD-qualified vendor junctions in one GDS cell."""
    if model not in ("PDIODE", "NDIODE"):
        raise ValueError("unsupported physical diode polarity %r" % model)
    diode = _layer_region(layout, cell, 57, recursive)
    lvsd = _layer_region(layout, cell, 60, recursive)
    active = _layer_region(layout, cell, 11, recursive)
    if model == "PDIODE":
        junctions = diode & active & _layer_region(layout, cell, 15, recursive)
        junctions &= _layer_region(layout, cell, 2, recursive)
    else:
        layers = {number: _layer_region(layout, cell, number, recursive)
                  for number in (2, 3, 4, 5, 6, 7, 8, 14)}
        bulk = db.Region(cell.bbox()).sized(int(round(0.05 / layout.dbu)))
        all_nwell = layers[2] | layers[4] | layers[7]
        all_pwell = layers[3] | layers[5] | layers[8]
        psub = ((bulk - all_nwell) - all_pwell) - layers[6]
        pwell = layers[3] | psub
        nwell = layers[2]
        junctions = (diode & active & layers[14] & pwell) - (diode & nwell)

    candidates = []
    for polygon in junctions.each_merged():
        region = db.Region(polygon)
        gate = region & lvsd
        if region.area() <= 0 or gate.area() <= 0:
            continue
        area = _area_m2(region, layout)
        gate_area = _area_m2(gate, layout)
        dbu_um = float(layout.dbu)
        width = float(gate.area()) * (dbu_um * dbu_um) / 0.2 * 1.0e-6
        length = (float(region.area()) / float(gate.area())) * 0.2 * 1.0e-6
        bbox = region.bbox()
        candidates.append({
            "region": region,
            "bbox_dbu": [bbox.left, bbox.bottom, bbox.right, bbox.top],
            "junction_area_m2": area,
            "lvsd_area_m2": gate_area,
            "W": width,
            "L": length,
        })
    return candidates


def _p2res_candidates(layout, cell, recursive=False):
    """Classify source P2RES exactly as vendor POLY2/RES/LVSD/PHRI geometry."""
    poly2 = _layer_region(layout, cell, 13, recursive)
    res = _layer_region(layout, cell, 51, recursive)
    lvsd = _layer_region(layout, cell, 60, recursive)
    phri = _layer_region(layout, cell, 21, recursive)
    contact = _layer_region(layout, cell, 31, recursive)
    metal1 = _layer_region(layout, cell, 32, recursive)

    low_res_markers = db.Region()
    for polygon in (res & lvsd).each_merged():
        marker = db.Region(polygon)
        if (marker & phri).is_empty():
            low_res_markers += marker
    bodies = poly2 & low_res_markers
    candidates = []
    dbu_um = float(layout.dbu)
    for polygon in bodies.each_merged():
        region = db.Region(polygon)
        bbox = polygon.bbox()
        if bbox.width() <= 0 or bbox.height() <= 0 or region.area() != bbox.width() * bbox.height():
            raise MagicExtractionError(
                "P2RES body in %s is not a single rectangle; refusing ambiguous vendor W/L" % cell.name)

        terminals = (poly2.interacting(region)) - lvsd
        terminal_regions = list(terminals.each_merged())
        if len(terminal_regions) != 2:
            raise MagicExtractionError(
                "P2RES body in %s has %d POLY2 terminal regions outside LVSD; expected two" %
                (cell.name, len(terminal_regions)))

        terminal_geometry = []
        coincident_boundary_dbu = 0.0
        for terminal in terminal_regions:
            end_contact = db.Region(terminal) & contact & metal1
            if end_contact.is_empty():
                raise MagicExtractionError(
                    "P2RES terminal in %s lacks a physical CONT-to-MET1 contact" % cell.name)
            terminal_bbox = terminal.bbox()
            contact_boxes = [[item.bbox().left, item.bbox().bottom,
                              item.bbox().right, item.bbox().top]
                             for item in end_contact.each_merged()]
            terminal_geometry.append({
                "terminal_bbox_dbu": [terminal_bbox.left, terminal_bbox.bottom,
                                       terminal_bbox.right, terminal_bbox.top],
                "contact_bboxes_dbu": contact_boxes,
            })
            terminal_region = db.Region(terminal)
            # The vendor MOSWL macro measures the two terminal-facing edges,
            # not whichever side of the resistor happens to be shorter.
            shared_boundary = (region.perimeter() + terminal_region.perimeter() -
                               (region | terminal_region).perimeter()) / 2.0
            if shared_boundary <= 0:
                raise MagicExtractionError("P2RES terminal does not touch its physical body")
            coincident_boundary_dbu += shared_boundary

        width_dbu = coincident_boundary_dbu / 2.0
        length_dbu = region.area() / width_dbu
        width_m = width_dbu * dbu_um * 1.0e-6
        length_m = length_dbu * dbu_um * 1.0e-6
        resistance_ohm = P2RES_SHEET_RESISTANCE_OHM_PER_SQUARE * length_dbu / width_dbu
        candidates.append({
            "region": region,
            "bbox_dbu": [bbox.left, bbox.bottom, bbox.right, bbox.top],
            "body_area_dbu2": region.area(),
            "properties": {"W": width_m, "L": length_m},
            "nominal_resistance_ohm": resistance_ohm,
            "terminal_geometry": terminal_geometry,
        })
    return candidates


def _parse_ext(path):
    records, ports, merges, lambda_units = [], [], [], None
    with Path(path).open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            try:
                fields = shlex.split(line)
            except ValueError as exc:
                raise MagicExtractionError("malformed Magic extraction record in %s: %s" % (path, exc))
            if not fields:
                continue
            if fields[0] == "scale" and len(fields) >= 4:
                lambda_units = float(fields[3])
            elif fields[0] == "port" and len(fields) >= 7:
                ports.append({"name": fields[1], "node_id": int(fields[2]),
                              "box_magic": [int(value) for value in fields[3:7]],
                              "layer": fields[7] if len(fields) > 7 else None})
            elif fields[0] == "merge" and len(fields) >= 3:
                merges.append((fields[1], fields[2]))
            elif fields[0] == "device" and len(fields) >= 7:
                model = fields[2].upper()
                if model in ("P2RES", "P2HRES"):
                    records.append({"kind": fields[1], "model": fields[2],
                                    "model_class": model,
                                    "box_magic": [int(value) for value in fields[3:7]],
                                    "terminals": [],
                                    "node_names": re.findall(r'"([^"]+)"', line),
                                    "ext_file": str(path)})
                elif len(fields) >= 9 and fields[1] in ("diode", "ndiode"):
                    if model not in NATIVE_MODELS:
                        raise MagicExtractionError(
                            "unexpected native diode model %r in %s" % (fields[2], path))
                    records.append({"kind": fields[1], "model": fields[2],
                                    "model_class": model,
                                    "box_magic": [int(value) for value in fields[3:7]],
                                    "terminals": [fields[7], fields[8]], "ext_file": str(path)})
    if records and (lambda_units is None or lambda_units <= 0):
        raise MagicExtractionError("Magic .ext lacks a valid coordinate scale: %s" % path)
    return {"records": records, "ports": ports, "merges": merges,
            "lambda_units": lambda_units}


class _NodeAliases:
    def __init__(self, merges):
        self.parent = {}
        for left, right in merges:
            self.union(left, right)

    def find(self, item):
        self.parent.setdefault(item.casefold(), item.casefold())
        root = item.casefold()
        while self.parent[root] != root:
            self.parent[root] = self.parent[self.parent[root]]
            root = self.parent[root]
        return root

    def union(self, left, right):
        a, b = self.find(left), self.find(right)
        if a != b:
            self.parent[b] = a


def _magic_bbox_to_gds(box_magic, layout, lambda_units):
    scale = lambda_units * 0.01 / float(layout.dbu)
    if scale <= 0:
        raise MagicExtractionError("invalid Magic/GDS coordinate scale")
    values = [int(round(value * scale)) for value in box_magic]
    left, bottom, right, top = values
    if right <= left:
        right = left + 1
    if top <= bottom:
        top = bottom + 1
    return db.Box(left, bottom, right, top)


def _match_geometry(ext_records, candidates, layout, lambda_units, context):
    if len(ext_records) != len(candidates):
        raise MagicExtractionError(
            "%s has %d native devices but %d independently measured gated junctions" %
            (context, len(ext_records), len(candidates)))
    unused = set(range(len(candidates)))
    matched = []
    for record in ext_records:
        probe = _magic_bbox_to_gds(record["box_magic"], layout, lambda_units)
        hits = [index for index in unused
                if not (candidates[index]["region"] & db.Region(probe)).is_empty()]
        if len(hits) != 1:
            raise MagicExtractionError(
                "%s device at Magic bbox %s intersects %d candidate junctions; geometry association is ambiguous" %
                (context, record["box_magic"], len(hits)))
        index = hits[0]
        unused.remove(index)
        matched.append((record, candidates[index]))
    if unused:
        raise MagicExtractionError("%s contains a qualified junction with no native Magic device" % context)
    return matched


def _device_records_from_spice(text):
    subckts, devices, top_ports = {}, [], []
    current = None
    for line_number, line in enumerate(text.splitlines()):
        stripped = line.strip()
        if not stripped or stripped.startswith(("*", "$")):
            continue
        try:
            fields = shlex.split(stripped)
        except ValueError as exc:
            raise MagicExtractionError("malformed native SPICE line %d: %s" % (line_number + 1, exc))
        if not fields:
            continue
        directive = fields[0].casefold()
        if directive == ".subckt":
            if len(fields) < 2:
                raise MagicExtractionError("malformed .subckt in native Magic SPICE")
            current = fields[1]
            subckts[current.casefold()] = {"name": current, "ports": fields[2:]}
            continue
        if directive == ".ends":
            current = None
            continue
        if fields[0][0].upper() == "D" and len(fields) >= 4:
            params = {}
            for item in fields[4:]:
                if "=" in item:
                    key, value = item.split("=", 1)
                    params[key.upper()] = value
            record = {"name": fields[0], "nodes": fields[1:3], "model": fields[3],
                      "model_class": fields[3].upper(), "cell": current,
                      "line_number": line_number, "fields": fields, "params": params}
            devices.append(record)
        if current is not None and current.casefold() == "":
            top_ports = []
    return subckts, devices


def _resistor_records_from_spice(text, default_cell=None):
    records = []
    current = None
    for line_number, line in enumerate(text.splitlines()):
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("*"):
            top = re.match(r"\*\s*Top level circuit\s+(\S+)", stripped, re.IGNORECASE)
            if top:
                default_cell = top.group(1)
            continue
        if stripped.startswith("$"):
            continue
        try:
            fields = shlex.split(stripped)
        except ValueError as exc:
            raise MagicExtractionError("malformed native SPICE line %d: %s" %
                                       (line_number + 1, exc))
        if not fields:
            continue
        directive = fields[0].casefold()
        if directive == ".subckt":
            if len(fields) < 2:
                raise MagicExtractionError("malformed .subckt in native Magic SPICE")
            current = fields[1]
            continue
        if directive == ".ends":
            current = None
            continue
        if fields[0][0].upper() != "R" or len(fields) < 3:
            continue

        params = {}
        for item in fields[3:]:
            if "=" in item:
                key, value = item.split("=", 1)
                params[key.upper()] = value
        model = next((item for item in fields[3:]
                      if item.upper() in ("P2RES", "P2HRES")), None)
        records.append({
            "name": fields[0], "nodes": fields[1:3], "model": model,
            "cell": current or default_cell, "line_number": line_number, "fields": fields,
            "params": params,
        })
    return records


def _spice_key(cell, model, nodes, aliases):
    canonical_nodes = tuple(sorted(aliases.find(node) for node in nodes))
    return ((cell or "").casefold(), model.casefold(), canonical_nodes)


def _annotate_native_netlist(native_dir, native_spice, layout_path, topcell):
    if db is None:
        raise MagicExtractionError("klayout.db is required for measured diode properties: %s" %
                                   KLAYOUT_DB_IMPORT_ERROR)
    layout = db.Layout()
    layout.read(str(layout_path))
    top = layout.cell(topcell)
    if top is None:
        raise MagicExtractionError("top cell %r is absent from %s" % (topcell, layout_path))

    ext_metadata, measured = {}, []
    ext_files = sorted(Path(native_dir).glob("*.ext"))
    if not ext_files:
        raise MagicExtractionError("Magic wrote no raw .ext files")
    seen_cells = set()
    for ext_path in ext_files:
        cell_name = ext_path.stem
        cell = layout.cell(cell_name)
        if cell is None:
            raise MagicExtractionError("Magic .ext cell %r is absent from input GDS" % cell_name)
        if cell_name.casefold() in seen_cells:
            raise MagicExtractionError("multiple Magic .ext files map to cell %r" % cell_name)
        seen_cells.add(cell_name.casefold())
        info = _parse_ext(ext_path)
        ext_metadata[cell_name.casefold()] = {**info, "cell_name": cell_name}
        for model_class, (_kind, native_model) in NATIVE_MODELS.items():
            native_rows = [row for row in info["records"] if row["model"].casefold() == native_model]
            candidates = _junction_candidates(layout, cell, model_class, recursive=True)
            association = _match_geometry(native_rows, candidates, layout, info["lambda_units"],
                                          "%s/%s" % (cell_name, model_class))
            aliases = _NodeAliases(info["merges"])
            for ext_record, geometry in association:
                row = dict(ext_record)
                row.update({"cell": cell_name, "properties": {"W": geometry["W"], "L": geometry["L"]},
                            "geometry": {key: value for key, value in geometry.items() if key != "region"},
                            "terminal_key": tuple(sorted(aliases.find(node) for node in ext_record["terminals"]))})
                measured.append(row)

    raw_text = Path(native_spice).read_text(encoding="utf-8", errors="replace")
    subckts, spice_devices = _device_records_from_spice(raw_text)
    spice_by_key = defaultdict(list)
    for record in spice_devices:
        aliases = ext_metadata.get((record["cell"] or "").casefold(), {"merges": []})
        dsu = _NodeAliases(aliases["merges"])
        key = _spice_key(record["cell"], record["model"], record["nodes"], dsu)
        spice_by_key[key].append(record)

    geometry_by_key = defaultdict(list)
    for row in measured:
        key = _spice_key(row["cell"], row["model"], row["terminals"],
                         _NodeAliases(ext_metadata[row["cell"].casefold()]["merges"]))
        geometry_by_key[key].append(row)

    if len(spice_devices) != len(measured):
        raise MagicExtractionError("native SPICE has %d diode records but Magic .ext geometry has %d" %
                                   (len(spice_devices), len(measured)))
    if set(spice_by_key) != set(geometry_by_key):
        raise MagicExtractionError("native SPICE terminal graph cannot be bijectively joined to Magic .ext devices")

    line_updates, annotations, geometry_groups = {}, [], []
    for key, records in spice_by_key.items():
        geometry_rows = geometry_by_key[key]
        if len(records) != len(geometry_rows):
            raise MagicExtractionError("native devices and .ext geometries have unequal terminal-signature multiplicity")
        property_values = {(row["properties"]["W"], row["properties"]["L"]) for row in geometry_rows}
        if len(property_values) != 1:
            raise MagicExtractionError(
                "different physical W/L geometries share one native terminal signature in %s; association is ambiguous" %
                (key[0] or "top cell"))
        properties = geometry_rows[0]["properties"]
        group_id = len(geometry_groups)
        geometry_groups.append({
            "id": group_id,
            "association": "unique" if len(records) == 1 else "equivalent_parallel_group",
            "cell": records[0]["cell"], "model": records[0]["model"],
            "native_instances": [device["name"] for device in records],
            "properties_SI_m": properties,
            "junctions": [{"geometry": row["geometry"], "ext_bbox_magic": row["box_magic"],
                           "ext_file": row["ext_file"]} for row in geometry_rows],
        })
        for device in records:
            fields = device["fields"]
            preserved = [item for item in fields[4:]
                         if not item.upper().startswith(("W=", "L="))]
            updated = fields[:4] + preserved + ["W=" + common.format_spice_value(properties["W"]),
                                                 "L=" + common.format_spice_value(properties["L"])]
            line_updates[device["line_number"]] = " ".join(updated)
            annotations.append({"cell": device["cell"], "native_instance": device["name"],
                                "native_model": device["model"], "native_terminals": device["nodes"],
                                "properties_SI_m": properties, "geometry_group": group_id})

    output_lines = raw_text.splitlines()
    for line_number, replacement in line_updates.items():
        output_lines[line_number] = replacement
    annotated_path = Path(native_dir).parent / "annotated.spice"
    annotated_path.write_text("\n".join(output_lines) + "\n", encoding="utf-8")

    for info in ext_metadata.values():
        for port in info["ports"]:
            port["node_id"] = int(port["node_id"])
    provenance = {"source_gds": str(Path(layout_path).resolve()), "source_cell": topcell,
                  "dbu_um": layout.dbu, "magic_native_spice": str(Path(native_spice).resolve()),
                  "annotated_spice": str(annotated_path.resolve()),
                  "native_diode_count": len(spice_devices), "annotations": annotations,
                  "geometry_groups": geometry_groups,
                  "ext_cells": [{"cell": info["cell_name"], "ports": info["ports"],
                                 "device_count": len(info["records"])} for info in ext_metadata.values()]}
    provenance_path = Path(native_dir).parent / "geometry_annotations.json"
    provenance_path.write_text(json.dumps(provenance, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return annotated_path, provenance


def _p2res_terminal_key(cell, nodes, aliases):
    if len(nodes) != 2:
        raise MagicExtractionError("native P2RES does not have exactly two terminals")
    canonical = [aliases.find(node) for node in nodes]
    if canonical[0] == canonical[1]:
        raise MagicExtractionError("native P2RES terminals collapse to one connected node")
    return ((cell or "").casefold(), tuple(sorted(canonical)))


def _annotate_native_p2res(native_dir, native_spice, layout_path, topcell,
                           annotated_path, provenance):
    """Match native P2RES devices to vendor regions and add only missing W/L."""
    if db is None:
        raise MagicExtractionError("klayout.db is required for measured P2RES properties: %s" %
                                   KLAYOUT_DB_IMPORT_ERROR)
    layout = db.Layout()
    layout.read(str(layout_path))
    if layout.cell(topcell) is None:
        raise MagicExtractionError("top cell %r is absent from %s" % (topcell, layout_path))

    ext_cells, ext_devices = {}, []
    ext_files = sorted(Path(native_dir).glob("*.ext"))
    if not ext_files:
        raise MagicExtractionError("Magic wrote no raw .ext files")
    for ext_path in ext_files:
        cell_name = ext_path.stem
        cell = layout.cell(cell_name)
        if cell is None:
            raise MagicExtractionError("Magic .ext cell %r is absent from input GDS" % cell_name)
        info = _parse_ext(ext_path)
        ext_cells[cell_name.casefold()] = info
        native_rows = [row for row in info["records"] if row["model_class"] == P2RES_MODEL]
        candidates = _p2res_candidates(layout, cell, recursive=True)
        for ext_record, geometry in _match_geometry(
                native_rows, candidates, layout, info["lambda_units"],
                "%s/%s" % (cell_name, P2RES_MODEL)):
            if len(ext_record["node_names"]) < 2:
                raise MagicExtractionError("native .ext P2RES record does not expose its device nodes")
            ext_devices.append({
                "cell": cell_name,
                "ext_record": ext_record,
                "geometry": geometry,
                "properties": geometry["properties"],
            })

    raw_text = Path(native_spice).read_text(encoding="utf-8", errors="replace")
    spice_records = [
        record for record in _resistor_records_from_spice(raw_text, topcell)
        if record["model"] is None or record["model"].upper() == P2RES_MODEL
    ]
    spice_by_cell, spice_by_key = defaultdict(list), defaultdict(list)
    for record in spice_records:
        cell_key = (record["cell"] or "").casefold()
        ext_info = ext_cells.get(cell_key)
        aliases = _NodeAliases(ext_info["merges"] if ext_info is not None else [])
        key = _p2res_terminal_key(record["cell"], record["nodes"], aliases)
        record["terminal_key"] = key
        spice_by_cell[cell_key].append(record)
        spice_by_key[key].append(record)

    extracted = defaultdict(list)
    for row in ext_devices:
        cell_key = row["cell"].casefold()
        aliases = _NodeAliases(ext_cells[cell_key]["merges"])
        ext_nodes = {aliases.find(node) for node in row["ext_record"]["node_names"]}
        possible = [record for record in spice_by_cell[cell_key]
                    if all(aliases.find(node) in ext_nodes for node in record["nodes"])]
        if not possible:
            raise MagicExtractionError(
                "native SPICE terminals are absent from the .ext P2RES device graph in %s" %
                row["cell"])
        keys = {record["terminal_key"] for record in possible}
        if len(keys) != 1:
            raise MagicExtractionError(
                "native .ext P2RES nodes ambiguously identify multiple SPICE terminal pairs in %s" %
                row["cell"])
        key = next(iter(keys))
        for record in possible:
            if record["model"] and record["model"].upper() != P2RES_MODEL:
                raise MagicExtractionError(
                    "native resistor %s shares P2RES .ext nodes but names model %s" %
                    (record["name"], record["model"]))
        row["native_terminals"] = possible[0]["nodes"]
        row["terminal_key"] = key
        extracted[key].append(row)

    unmatched_models = [record["name"] for record in spice_records
                        if record["model"] and record["model"].upper() == P2RES_MODEL and
                        record["terminal_key"] not in extracted]
    if unmatched_models:
        raise MagicExtractionError("native SPICE contains P2RES records without matching .ext devices: %s" %
                                   ", ".join(unmatched_models))
    line_updates, annotations, geometry_groups = {}, [], []
    for key, geometry_rows in extracted.items():
        spice_rows = spice_by_key.get(key, [])
        if len(spice_rows) != len(geometry_rows):
            raise MagicExtractionError(
                "native SPICE has %d P2RES records but Magic .ext has %d for terminal graph %s" %
                (len(spice_rows), len(geometry_rows), key))
        property_values = {(row["properties"]["W"], row["properties"]["L"])
                           for row in geometry_rows}
        if len(property_values) != 1:
            raise MagicExtractionError(
                "different P2RES W/L geometries share one native terminal signature; association is ambiguous")
        properties = geometry_rows[0]["properties"]
        group_id = len(geometry_groups)
        geometry_groups.append({
            "id": group_id,
            "association": "unique" if len(spice_rows) == 1 else "equivalent_parallel_group",
            "cell": geometry_rows[0]["cell"],
            "model": P2RES_MODEL,
            "native_instances": [device["name"] for device in spice_rows],
            "properties_SI_m": properties,
            "sheet_resistance_ohm_per_square": P2RES_SHEET_RESISTANCE_OHM_PER_SQUARE,
            "nominal_resistance_ohm": geometry_rows[0]["geometry"]["nominal_resistance_ohm"],
            "resistors": [{
                "geometry": {name: value for name, value in row["geometry"].items()
                             if name not in ("region", "properties")},
                "ext_bbox_magic": row["ext_record"]["box_magic"],
                "ext_file": row["ext_record"]["ext_file"],
            } for row in geometry_rows],
        })
        for device in spice_rows:
            fields = device["fields"]
            property_counts = Counter(
                item.split("=", 1)[0].upper() for item in fields[3:] if "=" in item)
            if any(property_counts[name] > 1 for name in ("W", "L")):
                raise MagicExtractionError("native P2RES %s has duplicate W/L parameters" % device["name"])
            present = {name for name in ("W", "L") if property_counts[name]}
            if present and present != {"W", "L"}:
                raise MagicExtractionError("native P2RES %s has incomplete W/L parameters" % device["name"])
            if present:
                for name in ("W", "L"):
                    actual = common.parse_spice_number(device["params"][name])
                    if actual != properties[name]:
                        raise MagicExtractionError(
                            "native P2RES %s %s=%s conflicts with vendor geometry %s" %
                            (device["name"], name, device["params"][name],
                             common.format_spice_value(properties[name])))
                annotation_applied = False
            else:
                updated = fields + ["W=" + common.format_spice_value(properties["W"]),
                                    "L=" + common.format_spice_value(properties["L"])]
                line_updates[device["line_number"]] = " ".join(updated)
                annotation_applied = True
            annotations.append({
                "cell": device["cell"],
                "native_instance": device["name"],
                "native_model": P2RES_MODEL,
                "spice_model_token": device["model"],
                "native_terminals": device["nodes"],
                "properties_SI_m": properties,
                "sheet_resistance_ohm_per_square": P2RES_SHEET_RESISTANCE_OHM_PER_SQUARE,
                "nominal_resistance_ohm": geometry_rows[0]["geometry"]["nominal_resistance_ohm"],
                "geometry_group": group_id,
                "vendor_WL_added_to_annotated_spice": annotation_applied,
            })

    output_lines = Path(annotated_path).read_text(encoding="utf-8", errors="replace").splitlines()
    for line_number, replacement in line_updates.items():
        output_lines[line_number] = replacement
    Path(annotated_path).write_text("\n".join(output_lines) + "\n", encoding="utf-8")

    provenance.update({
        "native_p2res_count": len(annotations),
        "p2res_annotations": annotations,
        "p2res_geometry_groups": geometry_groups,
        "p2res_property_units": {"W": "m", "L": "m", "resistance": "ohm",
                                 "sheet_resistance": "ohm/square"},
        "p2res_geometry_method": (
            "rectangular POLY2(13) intersect RES(51) and LVSD(60), excluding PHRI(21); "
            "W=PERIMETER_COINCIDE(body,terminals)/2, L=AREA(body)/W; both ends require CONT/MET1 contacts"),
        "annotated_spice": str(Path(annotated_path).resolve()),
    })
    provenance_path = Path(native_dir).parent / "geometry_annotations.json"
    provenance_path.write_text(json.dumps(provenance, indent=2, sort_keys=True) + "\n",
                               encoding="utf-8")
    return annotated_path, provenance


def _run_magic(gdsfile, topcell, output_dir, magic):
    gdsfile = Path(gdsfile).resolve()
    if not gdsfile.is_file():
        raise FileNotFoundError("input GDS does not exist: %s" % gdsfile)
    if not TECH.is_file():
        raise FileNotFoundError("canonical Magic technology file is missing: %s" % TECH)
    native_dir = Path(output_dir) / "native"
    if native_dir.exists():
        raise FileExistsError("refusing to overwrite prior Magic evidence: %s" % native_dir)
    native_dir.mkdir(parents=True)
    if db is None:
        raise MagicExtractionError("klayout.db is required for GDS import: %s" % KLAYOUT_DB_IMPORT_ERROR)
    # Resolve split PCell masks and transformed pin text before cifinput.
    # Magic's raw-GDS child flattening drops child port labels; disabling it
    # instead misclassifies contacts whose implant/well live in the parent.
    # Retain this geometry-preserving import copy alongside the native evidence.
    layout = db.Layout()
    layout.read(str(gdsfile))
    top = layout.cell(topcell)
    if top is None:
        raise MagicExtractionError("top cell %r is absent from %s" % (topcell, gdsfile))
    isolated = db.Layout()
    isolated.dbu = layout.dbu
    flat_top = isolated.create_cell(topcell)
    flat_top.copy_tree(top)
    flat_top.flatten(-1, True)
    import_gds = Path(output_dir) / "input_flat.gds"
    isolated.write(str(import_gds))
    commands = "\n".join([
        "tech load %s -noprompt" % _magic_quote(TECH),
        'cif istyle "lambda=0.10(ETRI)"',
        "gds flatglob none",
        "gds flatten no",
        "gds read %s" % _magic_quote(import_gds.resolve()),
        "::magic::load %s" % _magic_quote(topcell),
        "extract unique",
        "extract all",
        "ext2spice lvs",
        "ext2spice merge none",
        "ext2spice",
        "quit -noprompt", ""])
    command = [_resolve_executable(magic), "-dnull", "-noconsole"]
    try:
        completed = subprocess.run(command, input=commands, cwd=str(native_dir),
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, encoding="utf-8", errors="replace", check=False)
    except OSError as exc:
        (Path(output_dir) / "magic.log").write_text(str(exc) + "\n", encoding="utf-8")
        raise MagicExtractionError("could not execute Magic: %s" % exc)
    log_path = Path(output_dir) / "magic.log"
    log_path.write_text(completed.stdout, encoding="utf-8")
    if completed.returncode != 0:
        raise MagicExtractionError("Magic exited with status %d; see %s" % (completed.returncode, log_path))
    error_match = re.search(r"Total of\s+(\d+)\s+errors", completed.stdout, re.IGNORECASE)
    if error_match and int(error_match.group(1)):
        raise MagicExtractionError("Magic reported %s extraction errors; see %s" % (error_match.group(1), log_path))
    spice_files = [path for path in native_dir.glob("*.spice") if path.stem.casefold() == topcell.casefold()]
    if len(spice_files) != 1:
        raise MagicExtractionError("expected one native top-level SPICE file for %r, found %d" %
                                   (topcell, len(spice_files)))
    return native_dir, spice_files[0], log_path, command




def _assert_magic_case(case, annotated_path, provenance, expected_magic_ports=None):
    errors = []
    native = Path(provenance["magic_native_spice"]).read_text(encoding="utf-8", errors="replace")
    subckts, actual_devices = _device_records_from_spice(native)
    top_record = subckts.get(case["top"].casefold())
    if top_record is None:
        errors.append("native Magic SPICE lacks top .subckt %s" % case["top"])
        ports = []
    else:
        ports = top_record["ports"]
    assertions = case["assertions"]

    def source_label(node):
        for name in assertions.get("duplicate_port_names_separate_nodes", []):
            if re.fullmatch(re.escape(name) + r"_uq\d+", node, re.IGNORECASE):
                return name.casefold()
        return node.casefold()

    if expected_magic_ports is not None and Counter(source_label(p) for p in ports) != Counter(
            p.casefold() for p in expected_magic_ports):
        errors.append("Magic top ports %s do not preserve expected physical ports %s" %
                      (ports, expected_magic_ports))
    if len(actual_devices) != assertions["device_count"]:
        errors.append("Magic extracted %d native diodes; expected %d" %
                      (len(actual_devices), assertions["device_count"]))
    if assertions.get("no_device") and actual_devices:
        errors.append("DIODE/LVSD-gated recognition unexpectedly emitted a native diode")
    if "terminals" in assertions:
        actual = Counter((device["model"].upper(), tuple(source_label(node) for node in device["nodes"]))
                         for device in actual_devices)
        desired = Counter((model.upper(), tuple(node.casefold() for node in terminals))
                          for model, terminals in assertions["terminals"])
        if actual != desired:
            errors.append("native Magic terminal graph %s differs from expected %s" %
                          (list(actual.elements()), list(desired.elements())))
    if "terminal_missing_from_device" in assertions:
        missing = assertions["terminal_missing_from_device"].casefold()
        preserved = assertions.get("terminal_preserved_in_device", "MINUS").casefold()
        if any(missing in [node.casefold() for node in device["nodes"]] for device in actual_devices):
            errors.append("removed-contact side %s still reaches a native diode" % missing)
        if not any(preserved in [node.casefold() for node in device["nodes"]]
                   for device in actual_devices):
            errors.append("unaffected terminal %s was not preserved in Magic's device graph" % preserved)
    if "multiplicities" in assertions:
        actual_m = sorted(float(device["params"].get("M", "1")) for device in actual_devices)
        expected_m = sorted(float(value) for value in assertions["multiplicities"])
        if actual_m != expected_m:
            errors.append("native Magic multiplicities %s differ from %s" % (actual_m, expected_m))

    annotations = provenance["annotations"]
    for group in provenance["geometry_groups"]:
        locations = {(row["ext_file"], tuple(row["ext_bbox_magic"])) for row in group["junctions"]}
        if len(locations) != len(group["native_instances"]):
            errors.append("geometry group does not preserve every distinct native junction location")
    if "properties_match_geometry" in assertions:
        for row in annotations:
            errors.extend(common.property_differences(row["properties_SI_m"],
                                                      assertions["properties_match_geometry"]))
    if "properties_differ_from_reference" in assertions:
        reference = assertions["properties_differ_from_reference"]
        if not any((row["properties_SI_m"]["W"] != reference["W"] or
                    row["properties_SI_m"]["L"] != reference["L"]) for row in annotations):
            errors.append("GDS-measured Magic W/L did not differ from the negative reference")
    if "properties_by_terminal" in assertions:
        for terminal, expected in assertions["properties_by_terminal"].items():
            rows = [row for row in annotations
                    if terminal.casefold() in [node.casefold() for node in row["native_terminals"]]]
            if len(rows) != 1:
                errors.append("cannot uniquely bind measured properties to terminal %s" % terminal)
            else:
                errors.extend(common.property_differences(rows[0]["properties_SI_m"], expected))
    if "properties_per_device" in assertions and not assertions.get("properties_by_terminal"):
        actual_props = Counter((row["properties_SI_m"]["W"], row["properties_SI_m"]["L"])
                               for row in annotations)
        expected_props = Counter((item["W"], item["L"]) for item in assertions["properties_per_device"])
        if actual_props != expected_props:
            errors.append("per-device GDS measurements %s differ from expected geometry %s" %
                          (actual_props, expected_props))
    if "common_device_terminal_indices" in assertions and len(actual_devices) > 1:
        for index in assertions["common_device_terminal_indices"]:
            if len({device["nodes"][index].casefold() for device in actual_devices}) != 1:
                errors.append("device terminal index %d is not physically common in Magic's raw graph" % index)
    if "distinct_device_terminal_indices" in assertions and len(actual_devices) > 1:
        for index in assertions["distinct_device_terminal_indices"]:
            if len({device["nodes"][index].casefold() for device in actual_devices}) != len(actual_devices):
                errors.append("device terminal index %d is not distinct in Magic's raw graph" % index)
    if "duplicate_port_names_separate_nodes" in assertions:
        top_ext = Path(provenance["magic_native_spice"]).with_suffix(".ext")
        info = _parse_ext(top_ext)
        for name in assertions["duplicate_port_names_separate_nodes"]:
            ports_named = [port for port in info["ports"]
                           if port["name"].casefold() == name.casefold() or
                           port["name"].casefold().startswith(name.casefold() + "#") or
                           port["name"].casefold().startswith(name.casefold() + "_")]
            node_ids = {port["node_id"] for port in ports_named}
            if len(ports_named) < 2 or len(node_ids) < 2:
                errors.append("duplicate %s labels do not retain separate Magic port node IDs" % name)
    return errors, ports


def extract_magic_lvs(gdsfile, topcell, output_dir, magic="magic", netgen="netgen",
                      circuit=None, circuit_top=None, expected_match=True):
    """Extract Magic's native graph and annotate only vendor-grounded properties.

    Raw Magic ``.ext``/``.spice`` remain unmodified. Diode W/L and any missing
    P2RES W/L are added only to a separate annotated view after a fail-closed
    geometry and terminal-graph join.
    """
    output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    native_dir, native_spice, magic_log, magic_command = _run_magic(
        gdsfile, topcell, output_dir, magic)
    annotated_path, provenance = _annotate_native_netlist(
        native_dir, native_spice, gdsfile, topcell)
    annotated_path, provenance = _annotate_native_p2res(
        native_dir, native_spice, gdsfile, topcell, annotated_path, provenance)
    result = {"top": topcell, "layout": str(Path(gdsfile).resolve()),
              "native_spice": str(native_spice.resolve()),
              "annotated_spice": str(annotated_path.resolve()),
              "magic_log": str(magic_log.resolve()),
              "import_gds": str((output_dir / "input_flat.gds").resolve()),
              "geometry_annotations": str((output_dir / "geometry_annotations.json").resolve()),
              "native_diode_count": provenance["native_diode_count"],
              "native_p2res_count": provenance["native_p2res_count"],
              "magic_command": magic_command, "errors": []}
    if circuit is not None:
        reference = Path(circuit).resolve()
        if not reference.is_file():
            raise FileNotFoundError("reference circuit does not exist: %s" % reference)
        lvs = run_netgen_lvs(annotated_path, topcell, reference,
                             circuit_top or topcell, output_dir, netgen, expected_match)
        result["netgen"] = lvs
        result["errors"].extend(lvs["errors"])
    result["passed"] = not result["errors"]
    (output_dir / "summary.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n",
                                              encoding="utf-8")
    return result


def _case_physical_ports(case):
    """Magic keeps explicit GDS pins even where KLayout prunes unused pins."""
    if case["assertions"].get("no_device") or "terminal_missing_from_device" in case["assertions"]:
        return list(case["reference_ports"])
    return list(case["expected_layout_ports"])


def run_magic_matrix(output_dir, magic="magic", netgen="netgen"):
    """Run the shared source-verified diode cases through Magic and Netgen."""
    if db is None:
        raise MagicExtractionError("klayout.db is required in the PDK nix shell: %s" %
                                   KLAYOUT_DB_IMPORT_ERROR)
    output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    summary = {"status": "FAIL", "output_dir": str(output_dir), "cases": [], "errors": []}
    try:
        if not TECH.is_file():
            raise FileNotFoundError("canonical Magic technology file is missing: %s" % TECH)
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        source, assets, source_checks = common.verify_assets(manifest)
        run_dir = Path(tempfile.mkdtemp(prefix="run-", dir=str(output_dir)))
        cases, mutations, mutation_path = common.build_scenarios(run_dir, assets)
        summary.update({"official_source": {"path": str(source.resolve()),
                                            "sha256": common.sha256(source)},
                        "source_checks": source_checks,
                        "run_dir": str(run_dir.resolve()),
                        "fixture_mutations": str(mutation_path.resolve()),
                        "fixture_mutations_data": mutations,
                        "expected_matrix": []})
        for case in cases:
            expected_devices = []
            properties_by_device = case.get("device_properties", {})
            for name, plus, minus, multiplicity in case["devices"]:
                expected_devices.append({"name": name, "plus": plus, "minus": minus,
                                         "M": multiplicity,
                                         "properties_SI_m": properties_by_device.get(name, case["properties"])})
            summary["expected_matrix"].append({"case": case["name"],
                                               "expected_lvs": "MATCH" if case["expected_match"] else "MISMATCH",
                                               "reference_ports": case["reference_ports"],
                                               "expected_layout_ports": case["expected_layout_ports"],
                                               "expected_magic_ports": _case_physical_ports(case),
                                               "reference_devices": expected_devices,
                                               "assertions": case["assertions"]})
            case_dir = run_dir / "cases" / case["name"]
            case_dir.mkdir(parents=True, exist_ok=True)
            reference = case_dir / "reference.spice"
            common.write_reference(reference, case["top"], case["reference_ports"],
                                   case["model"], case["properties"], case["devices"],
                                   properties_by_device)
            case_result = {"name": case["name"],
                           "expected_lvs": "MATCH" if case["expected_match"] else "MISMATCH",
                           "layout": str(Path(case["layout"]).resolve()),
                           "reference": str(reference.resolve()), "errors": []}
            try:
                extracted = extract_magic_lvs(case["layout"], case["top"], case_dir,
                                              magic=magic, netgen=netgen, circuit=reference,
                                              circuit_top=case["top"],
                                              expected_match=case["expected_match"])
                case_result.update(extracted)
                assertion_errors, ports = _assert_magic_case(
                    case, Path(extracted["annotated_spice"]),
                    json.loads((case_dir / "geometry_annotations.json").read_text(encoding="utf-8")),
                    expected_magic_ports=_case_physical_ports(case))
                case_result["actual_magic_ports"] = ports
                case_result["errors"].extend(assertion_errors)
                case_result["passed"] = not case_result["errors"]
            except Exception as exc:
                case_result["errors"].append("%s: %s" % (type(exc).__name__, exc))
                case_result["passed"] = False
            summary["cases"].append(case_result)
    except Exception as exc:
        summary["errors"].append("%s: %s" % (type(exc).__name__, exc))
    if summary["cases"] and not summary["errors"] and all(case.get("passed") for case in summary["cases"]):
        summary["status"] = "PASS"
    summary_path = output_dir / "summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description="Native Magic extraction and ETRI050 Netgen LVS.")
    parser.add_argument("--output-dir", default="build/magic-device-extraction",
                        help="evidence directory (new runs are retained, never overwritten)")
    parser.add_argument("--magic", default="magic", help="Magic executable")
    parser.add_argument("--netgen", default="netgen", help="Netgen executable")
    parser.add_argument("--gdsfile", help="extract one arbitrary GDS instead of the shared matrix")
    parser.add_argument("--topcell", help="top cell for --gdsfile")
    parser.add_argument("--circuit", help="optional SPICE/CDL reference for generic Netgen LVS")
    parser.add_argument("--circuit-top", help="reference circuit top (defaults to --topcell)")
    parser.add_argument("--expect-lvs", choices=("match", "mismatch"), default="match",
                        help="expected result for generic --circuit comparison")
    args = parser.parse_args(argv)
    if bool(args.gdsfile) != bool(args.topcell):
        parser.error("--gdsfile and --topcell must be supplied together")
    if args.gdsfile:
        try:
            result = extract_magic_lvs(args.gdsfile, args.topcell, args.output_dir,
                                       magic=args.magic, netgen=args.netgen,
                                       circuit=args.circuit, circuit_top=args.circuit_top,
                                       expected_match=args.expect_lvs == "match")
            result["status"] = "PASS" if result["passed"] and args.circuit else "EXTRACTED" if result["passed"] else "FAIL"
            print("Magic extraction: %s" % result["status"])
            if "netgen" in result:
                print("LVS comparison: %s (expected %s; Netgen %s)" %
                      (result["netgen"]["status"], result["netgen"]["expected"],
                       result["netgen"]["netgen_status"]))
            print("Native SPICE: %s" % result["native_spice"])
            print("Annotated SPICE: %s" % result["annotated_spice"])
            return 0 if result["passed"] else 1
        except Exception as exc:
            print("ERROR: %s: %s" % (type(exc).__name__, exc), file=sys.stderr)
            return 1
    summary = run_magic_matrix(args.output_dir, magic=args.magic, netgen=args.netgen)
    print("Magic diode extraction/LVS: %s" % summary["status"])
    for error in summary["errors"]:
        print("ERROR: " + error)
    for case in summary["cases"]:
        lvs = case.get("netgen", {})
        print("%s %-48s expected=%-8s comparison=%s netgen=%s" %
              ("PASS" if case.get("passed") else "FAIL", case["name"],
               case["expected_lvs"], lvs.get("status", "NOT_RUN"), lvs.get("netgen_status", "NOT_RUN")))
        for error in case["errors"]:
            print("  " + error)
    print("Evidence: %s" % (Path(args.output_dir).resolve() / "summary.json"))
    return 0 if summary["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
