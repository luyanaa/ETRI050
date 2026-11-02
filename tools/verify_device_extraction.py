#!/usr/bin/env python3
"""Run the official ETRI050 diode extraction/LVS acceptance matrix.

Run from the PDK nix shell, for example:
  python3 tools/verify_device_extraction.py --output-dir build/devices --klayout klayout

Expected cases cover P/N polarity, independent terminal opens, DIODE/LVSD
recognition gates, exact W/L, model and port mismatches, strict positive-
integer multiplicity, physical M2/VIA1 wiring, duplicate labels on isolated
nets, shared/isolated wells, nearby devices, and transformed hierarchy.
Synthetic aggregate fixtures retain their added geometry in the report.
"""

import argparse
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    import klayout.db as db
except ImportError as exc:  # pragma: no cover - depends on the PDK environment
    db = None
    KLAYOUT_DB_IMPORT_ERROR = str(exc)
else:
    KLAYOUT_DB_IMPORT_ERROR = None


ROOT = Path(__file__).resolve().parents[1]
FIXTURE_ROOT = ROOT / "libs.ref/ETRI050/diode-fixtures"
MANIFEST_PATH = FIXTURE_ROOT / "manifest.json"
DECK_PATH = ROOT / "libs.tech/klayout/etri_05um.lvs"
TEXT_LAYERS = {41, 42, 44, 46, 47, 48}
COMPARE_LAYERS = tuple(range(0, 61)) + tuple(range(100, 110))
CONDUCTIVE_LAYERS = {11, 31, 32, 33, 34, 35, 36, 37}


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_layout(path, cell_name):
    layout = db.Layout()
    layout.read(str(path))
    cell = layout.cell(cell_name)
    if cell is None:
        raise ValueError("cell %r is absent from %s" % (cell_name, path))
    return layout, cell


def layer_region(layout, cell, layer):
    layer_index = layout.find_layer(layer, 0)
    if layer_index is None:
        return db.Region()
    return db.Region(cell.begin_shapes_rec(layer_index))


def check_fixture_geometry(source_path, fixture_path, cell_name):
    source, source_cell = load_layout(source_path, cell_name)
    fixture, fixture_cell = load_layout(fixture_path, cell_name)
    if not math.isclose(source.dbu, fixture.dbu, rel_tol=0.0, abs_tol=1e-15):
        raise ValueError("database-unit mismatch for %s" % cell_name)

    differences = []
    conductive_xor_shapes = 0
    for layer in COMPARE_LAYERS:
        if layer in TEXT_LAYERS:
            continue
        xor = layer_region(source, source_cell, layer) ^ layer_region(fixture, fixture_cell, layer)
        if not xor.is_empty():
            differences.append((layer, xor.count()))
        if layer in CONDUCTIVE_LAYERS:
            conductive_xor_shapes += xor.count()
    if differences:
        details = ", ".join("%d:%d" % item for item in differences)
        raise ValueError("non-text geometry XOR for %s is not zero (%s)" % (cell_name, details))
    return {"non_text_geometry_xor_shapes": 0, "conductive_geometry_xor_shapes": conductive_xor_shapes}


def verify_assets(manifest):
    source = FIXTURE_ROOT / manifest["source"]["archive_copy"]
    public_copy = (FIXTURE_ROOT / manifest["source"]["repository_copy"]).resolve()
    source_sha = manifest["source"]["sha256"]
    if not source.is_file() or sha256(source) != source_sha:
        raise ValueError("archived official source GDS is missing or has the wrong SHA-256")
    if not public_copy.is_file() or sha256(public_copy) != source_sha:
        raise ValueError("repository official GPIO GDS is missing or has the wrong SHA-256")
    if manifest["source"]["archive_sha256"] != source_sha:
        raise ValueError("archived source SHA-256 disagrees with the manifest")

    assets, source_checks = {}, {}
    for item in manifest["fixtures"]:
        fixture = FIXTURE_ROOT / item["path"]
        if not fixture.is_file() or sha256(fixture) != item["sha256"]:
            raise ValueError("fixture %s is missing or has the wrong SHA-256" % item["name"])
        if item["source_sha256"] != source_sha:
            raise ValueError("fixture %s cites a different official source SHA-256" % item["name"])
        xor = check_fixture_geometry(source, fixture, item["original_cell"])
        if xor["conductive_geometry_xor_shapes"] != item["conductive_geometry_xor"]:
            raise ValueError("fixture %s conductive XOR disagrees with its manifest" % item["name"])
        if xor["non_text_geometry_xor_shapes"] != item["all_layer_geometry_xor"]:
            raise ValueError("fixture %s non-text XOR disagrees with its manifest" % item["name"])
        assets[item["name"]] = {"path": fixture, "cell": item["original_cell"]}
        source_checks[item["name"]] = xor
    return source, assets, source_checks


def select_interacting(region, other):
    selected = db.Region()
    for polygon in region.each_merged():
        candidate = db.Region(polygon)
        if not (candidate & other).is_empty():
            selected += candidate
    return selected


def area_m2(region, layout):
    return float(region.area()) * (float(layout.dbu) * 1.0e-6) ** 2


def vendor_diode_properties(layout_path, cell_name, model):
    layout, cell = load_layout(layout_path, cell_name)
    cell.flatten(-1, True)
    layers = {number: layer_region(layout, cell, number) for number in (2, 3, 4, 5, 6, 7, 8, 11, 14, 15, 57, 60)}
    diode, lvsd = layers[57], layers[60]
    if diode.is_empty() or lvsd.is_empty():
        raise ValueError("%s fixture lacks DIODE or LVSD geometry" % model)

    if model == "PDIODE":
        diode_nwell = diode & layers[2]
        candidates = diode & layers[11] & layers[15] & diode_nwell
        device_region = select_interacting(candidates, lvsd)
    elif model == "NDIODE":
        # Calibre: PWELL = PWELLi OR PSUB, including the default P substrate.
        bulk = db.Region(cell.bbox()).sized(int(round(0.05 / layout.dbu)))
        all_nwell = layers[2] | layers[4] | layers[7]
        all_pwell = layers[3] | layers[5] | layers[8]
        psub = ((bulk - all_nwell) - all_pwell) - layers[6]
        diode_pwell = diode & (layers[3] | psub)
        diode_nwell = diode & layers[2]
        candidates = select_interacting(diode & layers[11] & layers[14], lvsd)
        device_region = (candidates & diode_pwell) - diode_nwell
    else:
        raise ValueError("unsupported diode class %r" % model)
    lvsd_region = device_region & lvsd
    device_area_dbu = device_region.area()
    lvsd_area_dbu = lvsd_region.area()
    if device_area_dbu <= 0 or lvsd_area_dbu <= 0:
        raise ValueError("%s vendor property regions are empty" % model)
    dbu_um = float(layout.dbu)
    width = float(lvsd_area_dbu) * (dbu_um * dbu_um) / 0.2 * 1.0e-6
    length = (float(device_area_dbu) / float(lvsd_area_dbu)) * 0.2 * 1.0e-6
    return {"W": width, "L": length}


def flatten_fixture(path, cell_name):
    layout, cell = load_layout(path, cell_name)
    cell.flatten(-1, True)
    return layout, cell


def shape_region(shape):
    if shape.is_box():
        return db.Region(shape.box)
    if shape.is_polygon():
        return db.Region(shape.polygon)
    if shape.is_path():
        return db.Region(shape.path.polygon())
    return db.Region()


def metal_component_at_label(cell, label_layer, metal_region, label_name):
    points = [shape.text.trans.disp for shape in cell.shapes(label_layer).each()
              if shape.is_text() and shape.text.string.strip().upper() == label_name.upper()]
    if len(points) != 1:
        raise ValueError("expected exactly one %s electrode label, found %d" % (label_name, len(points)))
    point = points[0]
    components = [polygon for polygon in metal_region.each_merged() if polygon.inside(point)]
    if len(components) != 1:
        raise ValueError("%s label lies inside %d actual MET1 components" % (label_name, len(components)))
    return point, components[0]


def remove_terminal_contacts(layout, cell, label_name):
    label_layer, metal_layer, contact_layer = (layout.find_layer(n, 0) for n in (42, 32, 31))
    if None in (label_layer, metal_layer, contact_layer):
        raise ValueError("fixture lacks MET1TXT, MET1, or CONT")
    metal_region = db.Region(cell.shapes(metal_layer))
    _, target_polygon = metal_component_at_label(cell, label_layer, metal_region, label_name)
    target = db.Region(target_polygon)

    contacts = cell.shapes(contact_layer)
    before = db.Region(contacts)
    remove = []
    removed_region = db.Region()
    for shape in contacts.each():
        geometry = shape_region(shape)
        if not geometry.is_empty() and not (geometry & target).is_empty():
            remove.append(shape)
            removed_region += geometry
    if not remove:
        raise ValueError("no CONT geometry touches the %s MET1 component" % label_name)
    for shape in remove:
        contacts.erase(shape)

    after = db.Region(contacts)
    observed_removed = before - after
    if not (observed_removed ^ removed_region).is_empty() or not (after - before).is_empty():
        raise ValueError("contact-open mutation changed geometry beyond the selected MET1 component")
    preserved_labels = []
    after_metal = db.Region(cell.shapes(metal_layer))
    for shape in cell.shapes(label_layer).each():
        if not shape.is_text() or shape.text.string.strip().upper() == label_name.upper():
            continue
        other_name = shape.text.string.strip().upper()
        _, other_polygon = metal_component_at_label(cell, label_layer, after_metal, other_name)
        if (db.Region(other_polygon) & after).is_empty():
            raise ValueError("unaffected %s contact was not preserved" % other_name)
        preserved_labels.append(other_name)
    return 31, {"operation": "remove_CONT_touching_actual_MET1_polygon", "label": label_name.upper(),
                "removed_shapes": len(remove), "removed_area_dbu2": removed_region.area(),
                "selected_metal_bbox_dbu": target_polygon.bbox().to_s(),
                "preserved_contact_labels": sorted(set(preserved_labels))}

def remove_diode_marker(layout, cell):
    layer = layout.find_layer(57, 0)
    if layer is None:
        raise ValueError("fixture has no DIODE marker layer")
    shapes = cell.shapes(layer)
    removed = sum(1 for _ in shapes.each())
    if not removed:
        raise ValueError("fixture has no DIODE marker shapes to remove")
    shapes.clear()
    return 57, {"operation": "remove_DIODE_marker", "removed_shapes": removed}


def remove_lvsd(layout, cell):
    layer = layout.find_layer(60, 0)
    if layer is None:
        raise ValueError("fixture has no LVSD layer")
    shapes = cell.shapes(layer)
    removed = sum(1 for _ in shapes.each())
    if not removed:
        raise ValueError("fixture has no LVSD geometry to remove")
    shapes.clear()
    return 60, {"operation": "remove_all_LVSD_geometry", "removed_shapes": removed}


def perturb_lvsd(layout, cell):
    diode = layer_region(layout, cell, 57)
    layer = layout.find_layer(60, 0)
    if layer is None:
        raise ValueError("fixture has no LVSD layer")
    shapes = cell.shapes(layer)
    original = db.Region(shapes)
    affected = original & diode
    if affected.is_empty():
        raise ValueError("fixture has no LVSD geometry inside the diode marker")
    box = affected.bbox()
    if box.width() >= box.height():
        strip = max(1, box.width() // 10)
        if strip >= box.width():
            raise ValueError("LVSD geometry is too small for a bounded size mutation")
        cut = db.Region(db.Box(box.left, box.bottom, box.left + strip, box.top))
    else:
        strip = max(1, box.height() // 10)
        if strip >= box.height():
            raise ValueError("LVSD geometry is too small for a bounded size mutation")
        cut = db.Region(db.Box(box.left, box.bottom, box.right, box.bottom + strip))
    changed = (original - affected) + (affected - cut)
    if changed.is_empty() or changed.area() >= original.area():
        raise ValueError("LVSD perturbation did not change a non-empty geometry")
    shapes.clear()
    for polygon in changed.each():
        shapes.insert(polygon)
    return 60, {"operation": "shave_10_percent_of_LVSD_bbox_along_long_axis_inside_DIODE",
                "original_lvsd_area_dbu2": original.area(), "changed_lvsd_area_dbu2": changed.area()}

def fragment_interior_lvsd(layout, cell):
    """Two interior LVSD islands must qualify one complete physical junction."""
    layer = layout.find_layer(60, 0)
    shapes = cell.shapes(layer)
    original = db.Region(shapes)
    junction = select_interacting(layer_region(layout, cell, 11) & layer_region(layout, cell, 57),
                                  original)
    if junction.count() != 1 or not junction.bbox().area() == junction.area():
        raise ValueError("fragmented-LVSD fixture requires one rectangular junction")
    box = junction.bbox()
    width, height = box.width(), original.bbox().height()
    y = box.bottom + box.height() // 2
    islands = db.Region()
    for fraction in (1, 5):
        x = box.left + fraction * width // 8
        islands.insert(db.Box(x, y, x + width // 4, y + height))
    if islands.count() != 2 or not (islands - junction.sized(-1)).is_empty():
        raise ValueError("LVSD islands must be disjoint and strictly inside the junction")
    shapes.clear()
    for polygon in islands.each():
        shapes.insert(polygon)
    return 60, {"operation": "replace_LVSD_with_two_strictly_interior_islands",
                "original_lvsd_area_dbu2": original.area(), "changed_lvsd_area_dbu2": islands.area(),
                "island_count": 2, "junction_area_dbu2": junction.area()}



def write_single_layer_variant(source_path, cell_name, output_path, operation):
    layout, cell = flatten_fixture(source_path, cell_name)
    layer, mutation = operation(layout, cell)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    layout.write(str(output_path))
    return {"path": str(output_path.resolve()), "layer": layer, **mutation}


def compose_pdiode_pair(source_path, cell_name, output_path, top_name, positive_labels,
                        merge_markers=False, share_well=False, negative_labels=("MINUS", "MINUS"),
                        wire_terminals=(), spacing_dbu=None, second_source_path=None,
                        rotation=None, mirror=False, hierarchical=False):
    """Build two independently placed official leaves plus explicit synthetic bridges."""
    source_layout, source_cell = flatten_fixture(source_path, cell_name)
    second_layout, second_cell = flatten_fixture(second_source_path or source_path, cell_name)
    if not math.isclose(source_layout.dbu, second_layout.dbu, rel_tol=0.0, abs_tol=1e-15):
        raise ValueError("pair fixture database units differ")
    destination = db.Layout()
    destination.dbu = source_layout.dbu
    top = destination.create_cell(top_name)

    def layer_map(layout):
        return {index: destination.layer(layout.get_info(index).layer, layout.get_info(index).datatype)
                for index in range(layout.layers())}

    def copy_shapes(cell, target, layers, positive_name, negative_name, transform):
        for source_index, destination_index in layers.items():
            target_shapes = target.shapes(destination_index)
            for shape in cell.shapes(source_index).each():
                if shape.is_text():
                    original = shape.text.string.strip().upper()
                    label = positive_name if original == "PLUS" else negative_name if original == "MINUS" else shape.text.string
                    target_shapes.insert(db.Text(label, transform * shape.text.trans))
                else:
                    target_shapes.insert(shape, transform)

    first_transform = db.Trans()
    first_box = first_transform * source_cell.bbox()
    rotation = 0 if rotation is None else rotation.angle if isinstance(rotation, db.Trans) else rotation
    mirror = bool(mirror)
    orientation = db.Trans(rotation, mirror, 0, 0)
    oriented_second_box = orientation * second_cell.bbox()
    spacing = max(1, int(round(20.0 / destination.dbu))) if spacing_dbu is None else int(spacing_dbu)
    second_transform = db.Trans(rotation, mirror,
                                first_box.right + spacing - oriented_second_box.left,
                                first_box.bottom - oriented_second_box.bottom)
    second_box = second_transform * second_cell.bbox()
    layer_maps = (layer_map(source_layout), layer_map(second_layout))

    if hierarchical:
        first_leaf = destination.create_cell(top_name + "_leaf_A")
        second_leaf = destination.create_cell(top_name + "_leaf_B")
        copy_shapes(source_cell, first_leaf, layer_maps[0], positive_labels[0], negative_labels[0], db.Trans())
        copy_shapes(second_cell, second_leaf, layer_maps[1], positive_labels[1], negative_labels[1], db.Trans())
        top.insert(db.CellInstArray(first_leaf.cell_index(), first_transform))
        top.insert(db.CellInstArray(second_leaf.cell_index(), second_transform))
    else:
        copy_shapes(source_cell, top, layer_maps[0], positive_labels[0], negative_labels[0], first_transform)
        copy_shapes(second_cell, top, layer_maps[1], positive_labels[1], negative_labels[1], second_transform)
    first_marker = layer_region(source_layout, source_cell, 57)
    second_marker = layer_region(second_layout, second_cell, 57)
    if first_marker.is_empty() or second_marker.is_empty():
        raise ValueError("pdiode pair leaf lacks DIODE marker geometry")
    first_marker.merge()
    second_marker.merge()
    if first_marker.count() != 1 or second_marker.count() != 1:
        raise ValueError("each pdiode pair leaf must have one connected DIODE marker")
    first_marker_box = first_transform * first_marker.bbox()
    second_marker_box = second_transform * second_marker.bbox()
    marker_gap = second_marker_box.left - first_marker_box.right
    bridges = {}
    if merge_markers:
        bottom = max(first_marker_box.bottom, second_marker_box.bottom)
        top_edge = min(first_marker_box.top, second_marker_box.top)
        if marker_gap <= 0 or top_edge <= bottom:
            raise ValueError("DIODE bridge requires separated leaves with overlapping vertical extent")
        bridge = db.Box(first_marker_box.right - 1, bottom, second_marker_box.left + 1, top_edge)
        top.shapes(destination.layer(57, 0)).insert(bridge)
        joined = layer_region(destination, top, 57)
        joined.merge()
        if joined.count() != 1:
            raise ValueError("synthetic DIODE bridge did not join the two marker regions")
        bridges["DIODE"] = [bridge.left, bridge.bottom, bridge.right, bridge.top]

    if share_well:
        first_well = layer_region(source_layout, source_cell, 2)
        second_well = layer_region(second_layout, second_cell, 2)
        if first_well.is_empty() or second_well.is_empty():
            raise ValueError("pdiode pair leaf lacks NWELL geometry")
        first_well_box = first_transform * first_well.bbox()
        second_well_box = second_transform * second_well.bbox()
        well_gap = second_well_box.left - first_well_box.right
        bottom = max(first_well_box.bottom, second_well_box.bottom)
        top_edge = min(first_well_box.top, second_well_box.top)
        if well_gap <= 0 or top_edge <= bottom:
            raise ValueError("NWELL bridge requires separated leaves with overlapping vertical extent")
        bridge = db.Box(first_well_box.right - 1, bottom, second_well_box.left + 1, top_edge)
        top.shapes(destination.layer(2, 0)).insert(bridge)
        joined = layer_region(destination, top, 2)
        joined.merge()
        if joined.count() != 1:
            raise ValueError("synthetic NWELL bridge did not join the two wells")
        bridges["NWELL"] = [bridge.left, bridge.bottom, bridge.right, bridge.top]

    if wire_terminals:

        def label_point(layout, cell, name):
            points = [shape.text.trans.disp for shape in cell.shapes(layout.find_layer(42, 0)).each()
                      if shape.is_text() and shape.text.string.strip().upper() == name.upper()]
            if len(points) != 1:
                raise ValueError("expected one %s label in each pair leaf" % name)
            point = points[0]
            # Text displacement is a Vector; translation acts on Point, not Vector.
            return db.Point(point.x, point.y)

        metal2 = top.shapes(destination.layer(34, 0))
        via1 = top.shapes(destination.layer(33, 0))
        route_width, via_half = max(2, int(round(0.5 / destination.dbu))), max(1, int(round(0.25 / destination.dbu)))
        routes = []
        for terminal in wire_terminals:
            p1 = first_transform * label_point(source_layout, source_cell, terminal)
            p2 = second_transform * label_point(second_layout, second_cell, terminal)
            if p1 == p2:
                raise ValueError("wired pair terminals coincide; no inter-device route was generated")
            corner = db.Point(p2.x, p1.y)
            points = [p1, p2] if p1.x == p2.x or p1.y == p2.y else [p1, corner, p2]
            metal2.insert(db.Path(points, route_width))
            for point in (p1, p2):
                via1.insert(db.Box(point.x - via_half, point.y - via_half,
                                   point.x + via_half, point.y + via_half))
            routes.append({"terminal": terminal.upper(), "from": [p1.x, p1.y], "to": [p2.x, p2.y],
                           "via_layer": 33, "route_layer": 34, "route_width_dbu": route_width})
        bridges["M2_parallel_wiring"] = routes

    output_path.parent.mkdir(parents=True, exist_ok=True)
    destination.write(str(output_path))
    return {"path": str(output_path.resolve()), "operation": "duplicate_official_pdiode10_leaf_twice",
            "top_cell": top_name, "positive_labels": list(positive_labels),
            "negative_labels": list(negative_labels), "marker_connection": "bridge" if merge_markers else "separate",
            "marker_gap_before_bridge_dbu": marker_gap, "shared_well": share_well,
            "wired_terminals": [terminal.upper() for terminal in wire_terminals],
            "added_geometry": bridges, "cell_spacing_dbu": spacing,
            "second_leaf": "trimmed_LVSD" if second_source_path else "official",
            "hierarchical": hierarchical, "rotation": int(rotation), "mirror": mirror,
            "second_bbox_dbu": [second_box.left, second_box.bottom, second_box.right, second_box.top]}


def verify_single_layer_mutations(base_path, cell_name, variants, expected_layers):
    base_layout, base_cell = flatten_fixture(base_path, cell_name)
    compared_layers = set(COMPARE_LAYERS) - TEXT_LAYERS
    for name, path in variants.items():
        changed_layout, changed_cell = flatten_fixture(path, cell_name)
        changed = {layer for layer in compared_layers
                   if not (layer_region(base_layout, base_cell, layer) ^ layer_region(changed_layout, changed_cell, layer)).is_empty()}
        if changed != expected_layers[name]:
            raise ValueError("negative fixture %s changed layers %s, expected only %s" %
                             (name, sorted(changed), sorted(expected_layers[name])))


def format_spice_value(value):
    return "%.17g" % value


def write_reference(path, top_name, ports, model, properties, devices, device_properties=None):
    header = ".SUBCKT %s" % top_name
    if ports:
        header += " " + " ".join(ports)
    lines = [header]
    device_properties = device_properties or {}
    for name, positive, negative, multiplicity in devices:
        device_params = device_properties.get(name, properties)
        lines.append("%s %s %s %s W=%s L=%s M=%s" %
                     (name, positive, negative, model, format_spice_value(device_params["W"]),
                      format_spice_value(device_params["L"]), format_spice_value(multiplicity)))
    lines.extend([".ENDS %s" % top_name, ""])
    path.write_text("\n".join(lines), encoding="utf-8")


def parse_spice_number(text):
    match = re.fullmatch(r"([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?)([a-zA-Z]*)", text.strip())
    if not match:
        raise ValueError("unrecognized SPICE numeric value %r" % text)
    scales = {"": 1.0, "T": 1e12, "G": 1e9, "MEG": 1e6, "K": 1e3, "M": 1e-3,
              "U": 1e-6, "N": 1e-9, "P": 1e-12, "F": 1e-15}
    suffix = match.group(2).upper()
    if suffix not in scales:
        raise ValueError("unsupported SPICE suffix %r" % suffix)
    return float(match.group(1)) * scales[suffix]


def parse_extracted_netlist(path, top=None):
    if not path.is_file():
        raise ValueError("layout netlist was not written: %s" % path)
    circuits, pending_pins, current = {}, [], None
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    for line in lines:
        pin_match = re.match(r"^\s*\*\s*pin\s+(\S+)", line, re.IGNORECASE)
        if pin_match:
            pin_name = pin_match.group(1).strip().strip('"').upper()
            if current is None:
                pending_pins.append(pin_name)
            else:
                current["ports"].append(pin_name)
            continue
        subckt_match = re.match(r"^\s*\.SUBCKT\s+(\S+)(.*)$", line, re.IGNORECASE)
        if subckt_match:
            name = subckt_match.group(1)
            current = {"name": name, "header_nodes": subckt_match.group(2).split(),
                       "ports": pending_pins, "net_names": {}, "devices": [], "instances": []}
            circuits[name.casefold()] = current
            pending_pins = []
            continue
        if re.match(r"^\s*\.ENDS(?:\s|$)", line, re.IGNORECASE):
            current = None
            continue
        if current is None:
            continue
        net_match = re.match(r"^\s*\*\s*net\s+(\S+)\s+(.+?)\s*$", line, re.IGNORECASE)
        if net_match:
            current["net_names"][net_match.group(1).upper()] = net_match.group(2).strip().strip('"').upper()
            continue
        tokens = line.strip().split()
        if len(tokens) < 2:
            continue
        first = tokens[0].upper()
        if first.startswith("D") and len(tokens) >= 4:
            parameters = {"M": 1.0}
            for token in tokens[4:]:
                if "=" in token:
                    key, value = token.split("=", 1)
                    parameters[key.upper()] = parse_spice_number(value)
            current["devices"].append({"name": tokens[0], "model": tokens[3].upper(),
                                       "local_nodes": [tokens[1].strip('"').upper(), tokens[2].strip('"').upper()],
                                       "parameters": parameters})
        elif first.startswith("X") and len(tokens) >= 3:
            current["instances"].append({"name": tokens[0], "nodes": [node.strip('"').upper() for node in tokens[1:-1]],
                                         "cell": tokens[-1].casefold()})

    if not circuits:
        # purge removes device-free circuits; the writer then emits only its header.
        if not lines or any(line.strip() and not line.lstrip().startswith("*") for line in lines):
            raise ValueError("layout netlist has records outside a .SUBCKT circuit")
        return {"ports": [], "port_nodes": [], "devices": [], "net_names": {}, "errors": []}
    if top is None:
        root = next(iter(circuits.values()))
    else:
        root = circuits.get(top.casefold())
        if root is None:
            raise ValueError("layout netlist has no top circuit %r" % top)

    port_nodes = [{"name": name, "node_id": root["header_nodes"][index].strip('"').upper()
                   if index < len(root["header_nodes"]) else None}
                  for index, name in enumerate(root["ports"])]
    effective_names = dict(root["net_names"])
    devices, recursion_errors = [], []
    if len(root["ports"]) != len(root["header_nodes"]):
        recursion_errors.append("top-level pin comments do not match .SUBCKT node multiplicity")

    def translate(node, mapping, prefix):
        node = node.strip('"').upper()
        if node in mapping:
            return mapping[node]
        return node if not prefix else prefix + "/" + node

    def flatten(circuit, mapping, prefix, stack):
        if circuit["name"].casefold() in stack:
            recursion_errors.append("recursive subcircuit hierarchy at %s" % circuit["name"])
            return
        for device in circuit["devices"]:
            terminal_nodes, terminal_names = [], []
            for node in device["local_nodes"]:
                root_node = translate(node, mapping, prefix)
                terminal_nodes.append(root_node)
                local_name = circuit["net_names"].get(node, root_node)
                if root_node not in effective_names:
                    effective_names[root_node] = local_name
                terminal_names.append(effective_names[root_node])
            devices.append({"name": (prefix + "/" if prefix else "") + device["name"],
                            "model": device["model"], "terminals": terminal_names,
                            "terminal_nodes": terminal_nodes, "parameters": device["parameters"]})
        for instance in circuit["instances"]:
            child = circuits.get(instance["cell"])
            if child is None:
                recursion_errors.append("missing subcircuit %s for %s" % (instance["cell"], instance["name"]))
                continue
            child_mapping = {}
            for node_index, formal in enumerate(child["header_nodes"]):
                if node_index < len(instance["nodes"]):
                    child_mapping[formal.strip('"').upper()] = translate(instance["nodes"][node_index], mapping, prefix)
            child_prefix = (prefix + "/" if prefix else "") + instance["name"]
            flatten(child, child_mapping, child_prefix, stack | {circuit["name"].casefold()})

    flatten(root, {}, "", set())
    return {"ports": [port["name"] for port in port_nodes], "port_nodes": port_nodes,
            "devices": devices, "net_names": effective_names, "errors": recursion_errors}


def property_differences(actual, expected):
    differences = []
    for key in ("W", "L"):
        if key not in actual:
            differences.append("missing %s" % key)
        elif actual[key] != expected[key]:
            differences.append("%s=%s expected %s" %
                              (key, format_spice_value(actual[key]), format_spice_value(expected[key])))
    return differences


def terminals_match(devices, expected):
    actual = sorted((device["model"], tuple(device["terminals"])) for device in devices)
    desired = sorted((model, tuple(terminals)) for model, terminals in expected)
    return actual == desired


def multiplicities_match(devices, expected):
    actual = sorted(device["parameters"].get("M", 1.0) for device in devices)
    return actual == sorted(expected)


def status_matches(returncode, output, expected_match):
    passed, failed = "LVS PASSED" in output, "LVS FAILED" in output
    if expected_match:
        return returncode == 0 and passed and not failed
    return returncode != 0 and failed and not passed


def build_scenarios(output_dir, assets):
    generated = output_dir / "fixtures"
    generated.mkdir(parents=True, exist_ok=True)
    pdiode, ndiode = assets["pdiode10"], assets["ndiode10"]
    p_props = vendor_diode_properties(pdiode["path"], pdiode["cell"], "PDIODE")
    n_props = vendor_diode_properties(ndiode["path"], ndiode["cell"], "NDIODE")

    fixtures = {
        "pdiode10_missing_plus_cont": generated / "pdiode10_missing_plus_cont.gds",
        "pdiode10_missing_minus_cont": generated / "pdiode10_missing_minus_cont.gds",
        "ndiode10_missing_plus_cont": generated / "ndiode10_missing_plus_cont.gds",
        "ndiode10_missing_minus_cont": generated / "ndiode10_missing_minus_cont.gds",
        "pdiode10_no_diode_marker": generated / "pdiode10_no_diode_marker.gds",
        "pdiode10_no_lvsd": generated / "pdiode10_no_lvsd.gds",
        "ndiode10_no_diode_marker": generated / "ndiode10_no_diode_marker.gds",
        "ndiode10_no_lvsd": generated / "ndiode10_no_lvsd.gds",
        "pdiode10_wrong_lvsd_size": generated / "pdiode10_wrong_lvsd_size.gds",
        "pdiode10_fragmented_interior_lvsd": generated / "pdiode10_fragmented_interior_lvsd.gds",
        "ndiode10_fragmented_interior_lvsd": generated / "ndiode10_fragmented_interior_lvsd.gds",
    }
    mutations = {}
    for name, fixture, label in (
            ("pdiode10_missing_plus_cont", pdiode, "PLUS"),
            ("pdiode10_missing_minus_cont", pdiode, "MINUS"),
            ("ndiode10_missing_plus_cont", ndiode, "PLUS"),
            ("ndiode10_missing_minus_cont", ndiode, "MINUS")):
        mutations[name] = write_single_layer_variant(
            fixture["path"], fixture["cell"], fixtures[name],
            lambda layout, cell, label=label: remove_terminal_contacts(layout, cell, label))
    for name, fixture, operation in (
            ("pdiode10_no_diode_marker", pdiode, remove_diode_marker),
            ("pdiode10_no_lvsd", pdiode, remove_lvsd),
            ("ndiode10_no_diode_marker", ndiode, remove_diode_marker),
            ("ndiode10_no_lvsd", ndiode, remove_lvsd),
            ("pdiode10_wrong_lvsd_size", pdiode, perturb_lvsd),
            ("pdiode10_fragmented_interior_lvsd", pdiode, fragment_interior_lvsd),
            ("ndiode10_fragmented_interior_lvsd", ndiode, fragment_interior_lvsd)):
        mutations[name] = write_single_layer_variant(
            fixture["path"], fixture["cell"], fixtures[name], operation)

    pair_paths = {
        "pdiode10_merged_parallel_m2": generated / "pdiode10_merged_parallel_m2.gds",
        "pdiode10_separated_parallel_m1": generated / "pdiode10_separated_parallel_m1.gds",
        "pdiode10_duplicate_labels_unwired": generated / "pdiode10_duplicate_labels_unwired.gds",
        "two_pdiode10_shared_well": generated / "two_pdiode10_shared_well.gds",
        "two_pdiode10_isolated_wells": generated / "two_pdiode10_isolated_wells.gds",
        "two_pdiode10_nearby_independent": generated / "two_pdiode10_nearby_independent.gds",
        "two_pdiode10_heterogeneous_hierarchy_mirror": generated / "two_pdiode10_heterogeneous_hierarchy_mirror.gds",
    }
    mutations["pdiode10_merged_parallel_m2"] = compose_pdiode_pair(
        pdiode["path"], pdiode["cell"], pair_paths["pdiode10_merged_parallel_m2"],
        "pdiode10_merged_parallel_m2", ("PLUS", "PLUS"), merge_markers=True,
        wire_terminals=("PLUS", "MINUS"))
    mutations["pdiode10_separated_parallel_m1"] = compose_pdiode_pair(
        pdiode["path"], pdiode["cell"], pair_paths["pdiode10_separated_parallel_m1"],
        "pdiode10_separated_parallel_m1", ("PLUS_A", "PLUS_B"),
        negative_labels=("MINUS_A", "MINUS_B"))
    mutations["pdiode10_duplicate_labels_unwired"] = compose_pdiode_pair(
        pdiode["path"], pdiode["cell"], pair_paths["pdiode10_duplicate_labels_unwired"],
        "pdiode10_duplicate_labels_unwired", ("PLUS", "PLUS"))
    mutations["two_pdiode10_shared_well"] = compose_pdiode_pair(
        pdiode["path"], pdiode["cell"], pair_paths["two_pdiode10_shared_well"],
        "two_pdiode10_shared_well", ("PLUS_A", "PLUS_B"), share_well=True)
    mutations["two_pdiode10_isolated_wells"] = compose_pdiode_pair(
        pdiode["path"], pdiode["cell"], pair_paths["two_pdiode10_isolated_wells"],
        "two_pdiode10_isolated_wells", ("PLUS_A", "PLUS_B"),
        negative_labels=("MINUS_A", "MINUS_B"))
    mutations["two_pdiode10_nearby_independent"] = compose_pdiode_pair(
        pdiode["path"], pdiode["cell"], pair_paths["two_pdiode10_nearby_independent"],
        "two_pdiode10_nearby_independent", ("PLUS_A", "PLUS_B"),
        negative_labels=("MINUS_A", "MINUS_B"), spacing_dbu=1)
    mutations["two_pdiode10_heterogeneous_hierarchy_mirror"] = compose_pdiode_pair(
        pdiode["path"], pdiode["cell"], pair_paths["two_pdiode10_heterogeneous_hierarchy_mirror"],
        "two_pdiode10_heterogeneous_hierarchy_mirror", ("PLUS_A", "PLUS_B"),
        negative_labels=("MINUS_A", "MINUS_B"), second_source_path=fixtures["pdiode10_wrong_lvsd_size"],
        rotation=db.Trans.R90, mirror=True, hierarchical=True)

    p_variants = {name: fixtures[name] for name in (
        "pdiode10_missing_plus_cont", "pdiode10_missing_minus_cont",
        "pdiode10_no_diode_marker", "pdiode10_no_lvsd", "pdiode10_wrong_lvsd_size",
        "pdiode10_fragmented_interior_lvsd")}
    n_variants = {name: fixtures[name] for name in (
        "ndiode10_missing_plus_cont", "ndiode10_missing_minus_cont",
        "ndiode10_no_diode_marker", "ndiode10_no_lvsd", "ndiode10_fragmented_interior_lvsd")}
    p_expected = {"pdiode10_missing_plus_cont": {31}, "pdiode10_missing_minus_cont": {31},
                  "pdiode10_no_diode_marker": {57}, "pdiode10_no_lvsd": {60},
                  "pdiode10_wrong_lvsd_size": {60}, "pdiode10_fragmented_interior_lvsd": {60}}
    n_expected = {"ndiode10_missing_plus_cont": {31}, "ndiode10_missing_minus_cont": {31},
                  "ndiode10_no_diode_marker": {57}, "ndiode10_no_lvsd": {60},
                  "ndiode10_fragmented_interior_lvsd": {60}}
    verify_single_layer_mutations(pdiode["path"], pdiode["cell"], p_variants, p_expected)
    verify_single_layer_mutations(ndiode["path"], ndiode["cell"], n_variants, n_expected)
    for name, layer in {**p_expected, **n_expected}.items():
        mutations[name]["changed_layers"] = sorted(layer)

    wrong_props = vendor_diode_properties(fixtures["pdiode10_wrong_lvsd_size"], pdiode["cell"], "PDIODE")
    ref_wl_perturbed = {key: value * (1.0 + 1.0e-9) for key, value in p_props.items()}
    mutation_path = output_dir / "fixture_mutations.json"
    mutation_path.write_text(json.dumps(mutations, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    cases = []

    def add(name, layout, top, model, properties, reference_ports, devices, match, assertions,
            expected_layout_ports=None, device_properties=None):
        case = {"name": name, "layout": Path(layout), "top": top, "model": model,
                "properties": properties, "reference_ports": list(reference_ports),
                "expected_layout_ports": list(reference_ports) if expected_layout_ports is None
                else list(expected_layout_ports),
                "devices": devices, "expected_match": match, "assertions": assertions}
        if device_properties:
            case["device_properties"] = device_properties
        cases.append(case)

    for name, fixture, model, properties in (("pdiode10", pdiode, "PDIODE", p_props),
                                             ("ndiode10", ndiode, "NDIODE", n_props)):
        top = fixture["cell"]
        add(name + "_correct", fixture["path"], top, model, properties, ["PLUS", "MINUS"],
            [("Dref", "PLUS", "MINUS", 1)], True,
            {"device_count": 1, "terminals": [(model, ("PLUS", "MINUS"))],
             "multiplicities": [1], "properties_match_geometry": properties})
        add(name + "_reversed", fixture["path"], top, model, properties, ["PLUS", "MINUS"],
            [("Dref", "MINUS", "PLUS", 1)], False,
            {"device_count": 1, "terminals": [(model, ("PLUS", "MINUS"))],
             "multiplicities": [1], "properties_match_geometry": properties})
        fragmented_name = name + "_fragmented_interior_lvsd"
        fragmented_props = vendor_diode_properties(fixtures[fragmented_name], top, model)
        add(fragmented_name, fixtures[fragmented_name], top, model, fragmented_props,
            ["PLUS", "MINUS"], [("Dref", "PLUS", "MINUS", 1)], True,
            {"device_count": 1, "terminals": [(model, ("PLUS", "MINUS"))],
             "multiplicities": [1], "properties_match_geometry": fragmented_props})

    for diode_name, fixture, model, props in (("pdiode10", pdiode, "PDIODE", p_props),
                                               ("ndiode10", ndiode, "NDIODE", n_props)):
        for terminal, other in (("PLUS", "MINUS"), ("MINUS", "PLUS")):
            name = "%s_missing_%s_cont" % (diode_name, terminal.lower())
            add(name, fixtures[name], fixture["cell"], model, props, ["PLUS", "MINUS"],
                [("Dref", "PLUS", "MINUS", 1)], False,
                {"device_count": 1, "terminal_missing_from_device": terminal,
                 "terminal_preserved_in_device": other, "multiplicities": [1],
                 "properties_match_geometry": props}, expected_layout_ports=[other])

    for diode_name, fixture, model, props in (("pdiode10", pdiode, "PDIODE", p_props),
                                               ("ndiode10", ndiode, "NDIODE", n_props)):
        for gate in ("no_diode_marker", "no_lvsd"):
            name = diode_name + "_" + gate
            add(name, fixtures[name], fixture["cell"], model, props, ["PLUS", "MINUS"],
                [("Dref", "PLUS", "MINUS", 1)], False,
                {"device_count": 0, "no_device": True}, expected_layout_ports=[])

    add("pdiode10_wrong_lvsd_size", fixtures["pdiode10_wrong_lvsd_size"], pdiode["cell"], "PDIODE",
        p_props, ["PLUS", "MINUS"], [("Dref", "PLUS", "MINUS", 1)], False,
        {"device_count": 1, "terminals": [("PDIODE", ("PLUS", "MINUS"))], "multiplicities": [1],
         "properties_match_geometry": wrong_props, "properties_differ_from_reference": p_props})
    add("pdiode10_wrong_reference_wl", pdiode["path"], pdiode["cell"], "PDIODE",
        ref_wl_perturbed, ["PLUS", "MINUS"], [("Dref", "PLUS", "MINUS", 1)], False,
        {"device_count": 1, "terminals": [("PDIODE", ("PLUS", "MINUS"))], "multiplicities": [1],
         "properties_match_geometry": p_props, "properties_differ_from_reference": ref_wl_perturbed})
    add("pdiode10_wrong_model", pdiode["path"], pdiode["cell"], "NDIODE", p_props,
        ["PLUS", "MINUS"], [("Dref", "PLUS", "MINUS", 1)], False,
        {"device_count": 1, "terminals": [("PDIODE", ("PLUS", "MINUS"))], "multiplicities": [1],
         "properties_match_geometry": p_props})
    add("pdiode10_renamed_minus_pin", pdiode["path"], pdiode["cell"], "PDIODE", p_props,
        ["PLUS", "RENAMED_MINUS"], [("Dref", "PLUS", "RENAMED_MINUS", 1)], False,
        {"device_count": 1, "terminals": [("PDIODE", ("PLUS", "MINUS"))],
         "multiplicities": [1], "properties_match_geometry": p_props},
        expected_layout_ports=["PLUS", "MINUS"])
    for invalid_m in (0, -1, 1.5):
        add("pdiode10_invalid_m_%s" % str(invalid_m).replace(".", "_").replace("-", "minus"),
            pdiode["path"], pdiode["cell"], "PDIODE", p_props, ["PLUS", "MINUS"],
            [("Dref", "PLUS", "MINUS", invalid_m)], False,
            {"device_count": 1, "terminals": [("PDIODE", ("PLUS", "MINUS"))],
             "multiplicities": [1], "properties_match_geometry": p_props})

    add("pdiode10_merged_parallel_m2", pair_paths["pdiode10_merged_parallel_m2"],
        "pdiode10_merged_parallel_m2", "PDIODE", p_props, ["PLUS", "MINUS"],
        [("Dref", "PLUS", "MINUS", 2)], True,
        {"device_count": 2, "terminals": [("PDIODE", ("PLUS", "MINUS"))] * 2,
         "multiplicities": [1, 1], "properties_match_geometry": p_props,
         "common_device_terminal_indices": [0, 1]})
    pair_ports = ["PLUS_A", "PLUS_B", "MINUS_A", "MINUS_B"]
    pair_devices = [("Dleft", "PLUS_A", "MINUS_A", 1), ("Dright", "PLUS_B", "MINUS_B", 1)]
    pair_assertions = {"device_count": 2, "terminals": [("PDIODE", ("PLUS_A", "MINUS_A")),
                                                         ("PDIODE", ("PLUS_B", "MINUS_B"))],
                       "multiplicities": [1, 1], "properties_match_geometry": p_props,
                       "distinct_device_terminal_indices": [0, 1]}
    add("pdiode10_separated_parallel_m1", pair_paths["pdiode10_separated_parallel_m1"],
        "pdiode10_separated_parallel_m1", "PDIODE", p_props, pair_ports, pair_devices, True,
        pair_assertions)
    add("pdiode10_duplicate_labels_unwired", pair_paths["pdiode10_duplicate_labels_unwired"],
        "pdiode10_duplicate_labels_unwired", "PDIODE", p_props, ["PLUS", "MINUS"],
        [("Dref", "PLUS", "MINUS", 2)], False,
        {"device_count": 2, "terminals": [("PDIODE", ("PLUS", "MINUS"))] * 2,
         "multiplicities": [1, 1], "properties_match_geometry": p_props,
         "duplicate_port_names_separate_nodes": ["PLUS", "MINUS"]},
        expected_layout_ports=["PLUS", "PLUS", "MINUS", "MINUS"])

    add("two_pdiode10_shared_well", pair_paths["two_pdiode10_shared_well"],
        "two_pdiode10_shared_well", "PDIODE", p_props, ["PLUS_A", "PLUS_B", "MINUS"],
        [("Dleft", "PLUS_A", "MINUS", 1), ("Dright", "PLUS_B", "MINUS", 1)], True,
        {"device_count": 2, "terminals": [("PDIODE", ("PLUS_A", "MINUS")),
                                           ("PDIODE", ("PLUS_B", "MINUS"))],
         "multiplicities": [1, 1], "properties_match_geometry": p_props,
         "common_device_terminal_indices": [1], "distinct_device_terminal_indices": [0]})
    for name in ("two_pdiode10_isolated_wells", "two_pdiode10_nearby_independent"):
        add(name, pair_paths[name], name, "PDIODE", p_props, pair_ports, pair_devices, True,
            pair_assertions)

    het_props = vendor_diode_properties(fixtures["pdiode10_wrong_lvsd_size"], pdiode["cell"], "PDIODE")
    heterogeneous_properties = {"Dleft": p_props, "Dright": het_props}
    add("two_pdiode10_heterogeneous_hierarchy_mirror",
        pair_paths["two_pdiode10_heterogeneous_hierarchy_mirror"],
        "two_pdiode10_heterogeneous_hierarchy_mirror", "PDIODE", p_props, pair_ports, pair_devices, True,
        {"device_count": 2, "terminals": [("PDIODE", ("PLUS_A", "MINUS_A")),
                                           ("PDIODE", ("PLUS_B", "MINUS_B"))],
         "multiplicities": [1, 1], "properties_per_device": [p_props, het_props],
         "properties_by_terminal": {"PLUS_A": p_props, "PLUS_B": het_props},
         "distinct_device_terminal_indices": [0, 1]},
        device_properties=heterogeneous_properties)
    return cases, mutations, mutation_path


def run_case(klayout, case, repo_root, output_dir):
    case_dir = output_dir / "cases" / case["name"]
    case_dir.mkdir(parents=True, exist_ok=True)
    netlist, report = case_dir / "layout.spice", case_dir / "report.lyrdb"
    circuit, log_path = case_dir / "reference.spice", case_dir / "run.log"
    device_properties = case.get("device_properties", {})
    write_reference(circuit, case["top"], case["reference_ports"], case["model"],
                    case["properties"], case["devices"], device_properties)
    reference_devices = []
    for name, positive, negative, multiplicity in case["devices"]:
        reference_devices.append({"name": name, "plus": positive, "minus": negative, "M": multiplicity,
                                  "properties": device_properties.get(name, case["properties"])})
    command = [klayout, "-b", "-r", str(DECK_PATH),
               "-rd", "gdsfile=" + str(case["layout"].resolve()),
               "-rd", "topcell=" + case["top"],
               "-rd", "netlistfile=" + str(netlist.resolve()),
               "-rd", "reportfile=" + str(report.resolve()),
               "-rd", "circuit=" + str(circuit.resolve())]
    result = {"name": case["name"], "expected": "MATCH" if case["expected_match"] else "MISMATCH",
              "reference_ports": case["reference_ports"], "expected_layout_ports": case["expected_layout_ports"],
              "reference_devices": reference_devices, "command": command, "returncode": None,
              "stdout_status": "MISSING", "passed": False, "layout": str(case["layout"].resolve()),
              "circuit": str(circuit.resolve()), "netlist": str(netlist.resolve()),
              "report": str(report.resolve()), "log": str(log_path.resolve()), "errors": []}
    try:
        completed = subprocess.run(command, cwd=str(repo_root), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, encoding="utf-8", errors="replace", check=False)
    except OSError as exc:
        log_path.write_text(str(exc) + "\n", encoding="utf-8")
        result["errors"].append("could not execute KLayout: %s" % exc)
        return result
    output = completed.stdout
    log_path.write_text(output, encoding="utf-8")
    result["returncode"] = completed.returncode
    result["stdout_status"] = "MATCH" if "LVS PASSED" in output else "MISMATCH" if "LVS FAILED" in output else "UNKNOWN"
    if not status_matches(completed.returncode, output, case["expected_match"]):
        result["errors"].append("process return code/output does not show the expected %s" % result["expected"])
    if report.is_file():
        result["report_saved"] = True
    else:
        result["errors"].append("KLayout did not write an LVS report")

    try:
        actual = parse_extracted_netlist(netlist, case["top"])
        result["actual_ports"], result["actual_port_nodes"] = actual["ports"], actual["port_nodes"]
        result["net_names"], result["devices"] = actual["net_names"], actual["devices"]
        result["extraction_errors"] = actual["errors"]
        if actual["errors"]:
            result["errors"].extend(actual["errors"])
        if sorted(actual["ports"]) != sorted(case["expected_layout_ports"]):
            result["errors"].append("top-level port multiset %s does not equal %s" %
                                     (actual["ports"], case["expected_layout_ports"]))
        assertions = case["assertions"]
        if len(actual["devices"]) != assertions["device_count"]:
            result["errors"].append("extracted %d diode devices, expected %d" %
                                     (len(actual["devices"]), assertions["device_count"]))
        if assertions.get("no_device") and actual["devices"]:
            result["errors"].append("device-recognition negative unexpectedly extracted a diode")
        if "terminals" in assertions and not terminals_match(actual["devices"], assertions["terminals"]):
            result["errors"].append("extracted diode terminal ownership is %s, expected %s" %
                                     ([device["terminals"] for device in actual["devices"]],
                                      [terminals for _, terminals in assertions["terminals"]]))
        if "multiplicities" in assertions and not multiplicities_match(actual["devices"], assertions["multiplicities"]):
            result["errors"].append("extracted device multiplicities %s, expected %s" %
                                     ([device["parameters"].get("M", 1.0) for device in actual["devices"]],
                                      assertions["multiplicities"]))
        if "terminal_missing_from_device" in assertions:
            missing = assertions["terminal_missing_from_device"].upper()
            if any(missing in device["terminals"] for device in actual["devices"]):
                result["errors"].append("removed-contact side %s still reaches the diode" % missing)
        if "terminal_preserved_in_device" in assertions:
            preserved = assertions["terminal_preserved_in_device"].upper()
            if not any(preserved in device["terminals"] for device in actual["devices"]):
                result["errors"].append("unaffected %s terminal was not preserved" % preserved)
        if "properties_match_geometry" in assertions:
            for device in actual["devices"]:
                result["errors"].extend(property_differences(device["parameters"], assertions["properties_match_geometry"]))
        if "properties_per_device" in assertions:
            actual_properties = sorted((device["parameters"].get("W"), device["parameters"].get("L"))
                                       for device in actual["devices"])
            expected_properties = sorted((properties.get("W"), properties.get("L"))
                                         for properties in assertions["properties_per_device"])
            if actual_properties != expected_properties:
                result["errors"].append("per-device W/L values %s do not equal geometry values %s" %
                                         (actual_properties, expected_properties))
        if "properties_by_terminal" in assertions:
            for terminal, properties in assertions["properties_by_terminal"].items():
                matching = [device for device in actual["devices"] if device["terminals"][0] == terminal]
                if len(matching) != 1:
                    result["errors"].append("expected one device with anode %s, found %d" % (terminal, len(matching)))
                else:
                    result["errors"].extend(property_differences(matching[0]["parameters"], properties))
        if "properties_differ_from_reference" in assertions and len(actual["devices"]) == 1:
            differences = property_differences(actual["devices"][0]["parameters"],
                                               assertions["properties_differ_from_reference"])
            if not differences:
                result["errors"].append("actual geometry unexpectedly equals mismatching reference W/L")
            else:
                result["observed_property_difference"] = differences
        for terminal_index in assertions.get("common_device_terminal_indices", []):
            nodes = [device["terminal_nodes"][terminal_index] for device in actual["devices"]]
            if len(nodes) < 2 or None in nodes or len(set(nodes)) != 1:
                result["errors"].append("device terminal index %d is not one shared raw net: %s" %
                                         (terminal_index, nodes))
        for terminal_index in assertions.get("distinct_device_terminal_indices", []):
            nodes = [device["terminal_nodes"][terminal_index] for device in actual["devices"]]
            if len(nodes) < 2 or None in nodes or len(set(nodes)) != len(nodes):
                result["errors"].append("device terminal index %d does not have distinct raw nets: %s" %
                                         (terminal_index, nodes))
        for name in assertions.get("duplicate_port_names_separate_nodes", []):
            nodes = [pin["node_id"] for pin in actual["port_nodes"] if pin["name"] == name.upper()]
            if len(nodes) < 2 or None in nodes or len(set(nodes)) != len(nodes):
                result["errors"].append("duplicate %s labels do not resolve to distinct raw nets: %s" %
                                         (name, nodes))
    except (OSError, UnicodeError, ValueError, KeyError, TypeError) as exc:
        result["errors"].append("could not validate extracted netlist: %s" % exc)
    result["passed"] = not result["errors"]
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Run actual KLayout diode LVS checks against official GPIO diode10 leaves.",
        epilog="Run inside nix-shell; each unique run retains report.lyrdb, layout.spice, reference.spice, and run.log.")
    parser.add_argument("--output-dir", default="build/device-extraction",
                        help="independent parent directory for generated fixtures and per-case evidence")
    parser.add_argument("--klayout", default="klayout", help="KLayout executable (default: klayout)")
    args = parser.parse_args(argv)
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    summary = {"status": "FAIL", "output_dir": str(output_dir), "expected_matrix": [],
               "source_checks": {}, "cases": [], "errors": []}
    try:
        if db is None:
            raise ValueError("klayout.db is required in the KLayout nix-shell: %s" % KLAYOUT_DB_IMPORT_ERROR)
        if not DECK_PATH.is_file():
            raise ValueError("canonical KLayout deck is missing: %s" % DECK_PATH)
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        source, assets, checks = verify_assets(manifest)
        summary["official_source"] = {"path": str(source.resolve()), "sha256": sha256(source)}
        summary["source_checks"] = checks
        run_dir = Path(tempfile.mkdtemp(prefix="run-", dir=str(output_dir)))
        summary["run_dir"] = str(run_dir.resolve())
        cases, mutations, mutation_path = build_scenarios(run_dir, assets)
        summary["fixture_mutations"] = str(mutation_path.resolve())
        expected_matrix = []
        for case in cases:
            references = []
            case_device_properties = case.get("device_properties", {})
            for name, plus, minus, multiplicity in case["devices"]:
                references.append({"name": name, "plus": plus, "minus": minus, "M": multiplicity,
                                   "properties": case_device_properties.get(name, case["properties"])})
            expected_matrix.append({"case": case["name"],
                                    "expected": "MATCH" if case["expected_match"] else "MISMATCH",
                                    "reference_ports": case["reference_ports"],
                                    "reference_devices": references,
                                    "expected_layout_ports": case["expected_layout_ports"],
                                    "assertions": case["assertions"]})
        summary["expected_matrix"] = expected_matrix
        klayout = args.klayout
        if "/" not in klayout:
            klayout = shutil.which(klayout) or klayout
        for case in cases:
            summary["cases"].append(run_case(klayout, case, ROOT, run_dir))
    except Exception as exc:
        summary["errors"].append("%s: %s" % (type(exc).__name__, exc))

    if summary["cases"] and all(case["passed"] for case in summary["cases"]) and not summary["errors"]:
        summary["status"] = "PASS"
    summary_path = output_dir / "summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("KLayout diode extraction: %s" % summary["status"])
    for error in summary["errors"]:
        print("ERROR: " + error)
    for case in summary["cases"]:
        print("%s %-39s expected=%-8s rc=%s report=%s" %
              ("PASS" if case["passed"] else "FAIL", case["name"], case["expected"],
               case["returncode"] if case["returncode"] is not None else "NOT_RUN",
               "saved" if case.get("report_saved") else "MISSING"))
        for error in case["errors"]:
            print("  " + error)
    print("Evidence: %s" % summary_path)
    return 0 if summary["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
