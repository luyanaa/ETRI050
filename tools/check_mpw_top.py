#!/usr/bin/env python3
"""Check a submitted MPW top GDS against explicit JSON evidence requirements.

Run from the repository's KLayout environment, for example:
  cd ~/librelane && nix-shell shell.nix --run \
    'python3 /path/to/ETRI050/tools/check_mpw_top.py --gds submitted.gds --manifest manifest.json'
"""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any


class CheckError(Exception):
    """Invalid input or unreadable layout evidence."""


ASSET_ROLES = {"frame", "pad", "seal_ring", "via_array"}


def _load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CheckError(f"cannot read JSON file {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise CheckError(f"JSON document must be an object: {path}")
    return value


def _manifest_string(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CheckError(f"{label} must be a non-empty string")
    return value


def _parse_layer(value: Any, label: str) -> tuple[int, int]:
    if (
        not isinstance(value, list)
        or len(value) != 2
        or any(not isinstance(part, int) or isinstance(part, bool) or part < 0 for part in value)
    ):
        raise CheckError(f"{label} must be [layer, datatype] using non-negative integers")
    return value[0], value[1]


def _coordinate(value: Any, label: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise CheckError(f"{label} must be a finite number in microns")
    try:
        result = Decimal(str(value))
    except InvalidOperation as exc:
        raise CheckError(f"{label} must be a finite number in microns") from exc
    if not result.is_finite():
        raise CheckError(f"{label} must be a finite number in microns")
    return result


def _parse_box(db: Any, layout: Any, value: Any, label: str) -> Any:
    if not isinstance(value, list) or len(value) != 4:
        raise CheckError(f"{label} must be [left, bottom, right, top] in microns")
    dbu = Decimal(str(layout.dbu))
    coordinates: list[int] = []
    for index, coordinate in enumerate(value):
        scaled = _coordinate(coordinate, f"{label}[{index}]") / dbu
        if scaled != scaled.to_integral_value():
            raise CheckError(f"{label}[{index}] is not representable at the GDS database-unit resolution")
        coordinates.append(int(scaled))
    left, bottom, right, top = coordinates
    if right <= left or top <= bottom:
        raise CheckError(f"{label} must have positive width and height")
    return db.Box(left, bottom, right, top)


def _box_um(box: Any, dbu: float) -> list[float]:
    return [float(box.left * dbu), float(box.bottom * dbu), float(box.right * dbu), float(box.top * dbu)]


def _box_is_nonempty(box: Any) -> bool:
    return box.width() > 0 and box.height() > 0


def _box_inside(inner: Any, outer: Any) -> bool:
    return (
        inner.left >= outer.left
        and inner.bottom >= outer.bottom
        and inner.right <= outer.right
        and inner.top <= outer.top
    )


def _layer_index(layout: Any, layer_spec: tuple[int, int]) -> int | None:
    for layer_index in layout.layer_indexes():
        info = layout.get_info(layer_index)
        if info.layer == layer_spec[0] and info.datatype == layer_spec[1]:
            return layer_index
    return None


def _direct_layer_geometry(cell: Any, layer_index: int | None) -> tuple[int, Any | None]:
    if layer_index is None:
        return 0, None
    count = 0
    result = None
    for shape in cell.shapes(layer_index).each():
        count += 1
        shape_box = shape.bbox()
        result = shape_box if result is None else result + shape_box
    return count, result


def _recursive_layer_geometry(cell: Any, layer_index: int | None) -> tuple[int, Any | None]:
    if layer_index is None:
        return 0, None
    iterator = cell.begin_shapes_rec(layer_index)
    count = 0
    result = None
    while not iterator.at_end():
        shape_box = iterator.trans() * iterator.shape().bbox()
        count += 1
        result = shape_box if result is None else result + shape_box
        iterator.next()
    return count, result


def _reachable_cells(root: Any, layout: Any) -> dict[str, Any]:
    reached: dict[int, Any] = {}
    pending = [root]
    while pending:
        cell = pending.pop()
        index = cell.cell_index()
        if index in reached:
            continue
        reached[index] = cell
        child_indices = sorted({instance.cell_index for instance in cell.each_inst()}, reverse=True)
        pending.extend(layout.cell(child_index) for child_index in child_indices)
    cells = sorted(reached.values(), key=lambda item: (item.name.casefold(), item.name))
    return {cell.name: cell for cell in cells}


def _read_layout(db: Any, path: Path, label: str) -> Any:
    if not path.is_file():
        raise CheckError(f"{label} GDS does not exist: {path}")
    layout = db.Layout()
    try:
        layout.read(str(path))
    except Exception as exc:
        raise CheckError(f"cannot read {label} GDS {path}: {exc}") from exc
    if not list(layout.each_cell()):
        raise CheckError(f"{label} GDS contains no cells: {path}")
    return layout


def _source_path(manifest_path: Path, source: dict[str, Any], label: str) -> tuple[Path, str]:
    path_text = _manifest_string(source.get("path"), f"{label}.source.path")
    cell_name = _manifest_string(source.get("cell"), f"{label}.source.cell")
    path = Path(path_text).expanduser()
    if not path.is_absolute():
        path = manifest_path.parent / path
    return path.resolve(), cell_name


def _asset_sort_key(asset: dict[str, Any]) -> tuple[str, str, str, str]:
    source = asset.get("source")
    source_path = source.get("path", "") if isinstance(source, dict) else ""
    return (
        str(asset.get("role", "")).casefold(),
        str(asset.get("name", "")).casefold(),
        str(asset.get("cell", "")).casefold(),
        str(source_path).casefold(),
    )


def _asset_check(
    db: Any,
    manifest_path: Path,
    reachable: dict[str, Any],
    asset: dict[str, Any],
    source_layouts: dict[Path, Any],
) -> dict[str, Any]:
    role = _manifest_string(asset.get("role"), "asset.role")
    if role not in ASSET_ROLES:
        raise CheckError(f"asset.role must be one of {', '.join(sorted(ASSET_ROLES))}")
    required = asset.get("required", True)
    if not isinstance(required, bool):
        raise CheckError(f"asset {role}.required must be a boolean")
    name = asset.get("name", "")
    if name and not isinstance(name, str):
        raise CheckError(f"asset {role}.name must be a string")

    source = asset.get("source")
    source_cell = None
    source_description = None
    source_error = None
    if source is not None:
        if not isinstance(source, dict):
            raise CheckError(f"asset {role}.source must be an object")
        source_file, source_cell = _source_path(manifest_path, source, f"asset {role}")
        source_description = f"{source_file}:{source_cell}"
        source_layout = source_layouts.get(source_file)
        if source_layout is None:
            try:
                source_layout = _read_layout(db, source_file, f"{role} source")
                source_layouts[source_file] = source_layout
            except CheckError as exc:
                source_error = str(exc)
        if source_error is None and not source_layout.has_cell(source_cell):
            source_error = f"source cell {source_cell!r} is absent from {source_file}"

    target_cell = asset.get("cell", source_cell)
    if target_cell is None:
        raise CheckError(f"asset {role} must declare cell or source")
    target_cell = _manifest_string(target_cell, f"asset {role}.cell")
    target_present = target_cell in reachable
    source_present = source is None or source_error is None
    present = target_present and source_present
    if present:
        status = "present"
        detail = f"reachable cell {target_cell!r}"
        if source_description:
            detail += f"; source {source_description}"
    else:
        status = "missing" if required else "not_present_optional"
        absent: list[str] = []
        if not target_present:
            absent.append(f"reachable cell {target_cell!r} is absent from the requested top hierarchy")
        if source_error:
            absent.append(source_error)
        detail = "; ".join(absent)
    result = {
        "role": role,
        "cell": target_cell,
        "required": required,
        "status": status,
        "detail": detail,
    }
    if name:
        result["name"] = name
    if source_description:
        result["source"] = source_description
    return result


def _top_boundary_check(db: Any, layout: Any, top: Any, manifest: dict[str, Any]) -> dict[str, Any]:
    computed_box = top.bbox()
    boundary = manifest.get("top_boundary")
    if boundary is None:
        present = _box_is_nonempty(computed_box)
        return {
            "name": "top_boundary",
            "status": "present" if present else "missing",
            "detail": "non-empty requested-top geometry extent" if present else "requested top has no non-empty geometry extent",
            "bbox_um": _box_um(computed_box, layout.dbu) if present else None,
            "source": "computed_top_extent",
        }

    layer_spec = _parse_layer(boundary["layer"], "top_boundary.layer") if "layer" in boundary else None
    expected_box = _parse_box(db, layout, boundary["bbox_um"], "top_boundary.bbox_um") if "bbox_um" in boundary else None
    if layer_spec is None and expected_box is None:
        raise CheckError("top_boundary must specify layer, bbox_um, or both")
    observed_box = computed_box
    source = "computed_top_extent"
    shape_count = None
    if layer_spec is not None:
        layer_index = _layer_index(layout, layer_spec)
        shape_count, layer_box = _direct_layer_geometry(top, layer_index)
        if layer_box is None:
            return {
                "name": "top_boundary",
                "status": "missing",
                "detail": f"no direct top-cell geometry on layer {layer_spec[0]}/{layer_spec[1]}",
                "layer": list(layer_spec),
                "shape_count": 0,
            }
        observed_box = layer_box
        source = "direct_top_layer_geometry"
    if not _box_is_nonempty(observed_box):
        return {"name": "top_boundary", "status": "missing", "detail": "declared boundary has an empty geometry extent"}
    if expected_box is not None and observed_box != expected_box:
        return {
            "name": "top_boundary",
            "status": "failed",
            "detail": "observed boundary does not match declared bbox_um",
            "bbox_um": _box_um(observed_box, layout.dbu),
            "expected_bbox_um": _box_um(expected_box, layout.dbu),
            "source": source,
        }
    result = {
        "name": "top_boundary",
        "status": "present",
        "detail": "declared boundary geometry is present",
        "bbox_um": _box_um(observed_box, layout.dbu),
        "source": source,
    }
    if layer_spec is not None:
        result["layer"] = list(layer_spec)
        result["shape_count"] = shape_count
    if expected_box is not None:
        result["expected_bbox_um"] = _box_um(expected_box, layout.dbu)
    return result


def _seal_ring_check(db: Any, layout: Any, top: Any, reachable: dict[str, Any], manifest: dict[str, Any]) -> dict[str, Any]:
    declaration = manifest.get("seal_ring_geometry")
    if declaration is None:
        return {
            "name": "seal_ring_geometry",
            "status": "not_specified",
            "detail": "no seal-ring cell or layer geometry check was declared",
        }
    cell_name = declaration.get("cell")
    if cell_name is not None:
        cell_name = _manifest_string(cell_name, "seal_ring_geometry.cell")
        if cell_name not in reachable:
            return {
                "name": "seal_ring_geometry",
                "status": "missing",
                "detail": f"seal-ring cell {cell_name!r} is absent from the requested top hierarchy",
            }
        root = reachable[cell_name]
    else:
        root = top
    layer_spec = _parse_layer(declaration["layer"], "seal_ring_geometry.layer") if "layer" in declaration else None
    bounds = _parse_box(db, layout, declaration["bounds_um"], "seal_ring_geometry.bounds_um") if "bounds_um" in declaration else None
    if cell_name is None and layer_spec is None:
        raise CheckError("seal_ring_geometry must specify cell, layer, or both")

    shape_count = 0
    if layer_spec is not None:
        layer_index = _layer_index(layout, layer_spec)
        shape_count, observed_box = _recursive_layer_geometry(root, layer_index)
        if shape_count == 0:
            return {
                "name": "seal_ring_geometry",
                "status": "missing",
                "detail": f"no seal-ring geometry on layer {layer_spec[0]}/{layer_spec[1]}",
                "layer": list(layer_spec),
                "cell": cell_name,
                "shape_count": 0,
            }
    else:
        observed_box = root.bbox()
        if not _box_is_nonempty(observed_box):
            return {
                "name": "seal_ring_geometry",
                "status": "missing",
                "detail": f"seal-ring cell {cell_name!r} has no non-empty geometry extent",
                "cell": cell_name,
            }
    if not _box_is_nonempty(observed_box):
        return {"name": "seal_ring_geometry", "status": "missing", "detail": "seal-ring geometry has no non-empty extent"}
    if bounds is not None and not _box_inside(observed_box, bounds):
        return {
            "name": "seal_ring_geometry",
            "status": "failed",
            "detail": "seal-ring geometry extends outside declared bounds_um",
            "bbox_um": _box_um(observed_box, layout.dbu),
            "bounds_um": _box_um(bounds, layout.dbu),
        }
    result = {
        "name": "seal_ring_geometry",
        "status": "present",
        "detail": "declared seal-ring cell/layer geometry is present and within declared bounds when provided",
        "bbox_um": _box_um(observed_box, layout.dbu),
    }
    if cell_name is not None:
        result["cell"] = cell_name
    if layer_spec is not None:
        result["layer"] = list(layer_spec)
        result["shape_count"] = shape_count
    if bounds is not None:
        result["bounds_um"] = _box_um(bounds, layout.dbu)
    return result


def _keepout_checks(db: Any, layout: Any, top: Any, manifest: dict[str, Any]) -> list[dict[str, Any]]:
    declarations = manifest.get("keepouts", [])
    result: list[dict[str, Any]] = []
    all_layer_indexes = sorted(
        layout.layer_indexes(),
        key=lambda index: (layout.get_info(index).layer, layout.get_info(index).datatype),
    )
    for position, declaration in enumerate(declarations):
        label = f"keepouts[{position}]"
        name = _manifest_string(declaration.get("name", f"keepout_{position + 1}"), f"{label}.name")
        scope = declaration.get("scope", "core/frame")
        if not isinstance(scope, str) or not scope:
            raise CheckError(f"{label}.scope must be a non-empty string")
        box = _parse_box(db, layout, declaration.get("bbox_um"), f"{label}.bbox_um")
        if "layers" in declaration:
            layers = declaration["layers"]
            if not isinstance(layers, list) or not layers:
                raise CheckError(f"{label}.layers must be a non-empty array of [layer, datatype] pairs")
            layer_specs = sorted({_parse_layer(value, f"{label}.layers") for value in layers})
            layer_indexes = [(spec, _layer_index(layout, spec)) for spec in layer_specs]
        else:
            layer_indexes = [
                ((layout.get_info(index).layer, layout.get_info(index).datatype), index)
                for index in all_layer_indexes
            ]

        collisions: list[tuple[int, int, tuple[int, int, int, int]]] = []
        checked_shapes = 0
        for layer_spec, layer_index in layer_indexes:
            if layer_index is None:
                continue
            iterator = top.begin_shapes_rec(layer_index)
            while not iterator.at_end():
                shape_box = iterator.trans() * iterator.shape().bbox()
                checked_shapes += 1
                if not (
                    shape_box.right < box.left
                    or shape_box.left > box.right
                    or shape_box.top < box.bottom
                    or shape_box.bottom > box.top
                ):
                    collisions.append((layer_spec[0], layer_spec[1], (shape_box.left, shape_box.bottom, shape_box.right, shape_box.top)))
                iterator.next()
        collisions.sort()
        entry = {
            "name": name,
            "scope": scope,
            "status": "failed" if collisions else "present",
            "detail": "geometry intersects declared keep-out box" if collisions else "no geometry intersects declared keep-out box",
            "bbox_um": _box_um(box, layout.dbu),
            "checked_shape_count": checked_shapes,
            "collision_count": len(collisions),
        }
        entry["layers"] = [list(spec) for spec, _ in layer_indexes]
        if collisions:
            layer, datatype, coordinates = collisions[0]
            entry["first_collision"] = {
                "layer": [layer, datatype],
                "bbox_um": [float(value * layout.dbu) for value in coordinates],
            }
        result.append(entry)
    return sorted(result, key=lambda item: (item["scope"].casefold(), item["name"].casefold(), item["name"]))


def _top_geometry(top: Any, layout: Any) -> dict[str, Any]:
    direct_shape_count = sum(top.shapes(layer_index).size() for layer_index in layout.layer_indexes())
    instance_arrays = 0
    instance_placements = 0
    for instance in top.each_inst():
        instance_arrays += 1
        instance_placements += max(1, instance.na) * max(1, instance.nb)
    box = top.bbox()
    present = _box_is_nonempty(box)
    return {
        "name": "top_geometry",
        "status": "present" if present else "missing",
        "detail": "requested top has non-empty hierarchical geometry extent" if present else "requested top has no non-empty geometry extent",
        "bbox_um": _box_um(box, layout.dbu) if present else None,
        "direct_shape_count": direct_shape_count,
        "top_instance_arrays": instance_arrays,
        "top_instance_placements": instance_placements,
    }


def _validate_manifest(manifest: dict[str, Any]) -> str:
    if type(manifest.get("format_version")) is not int or manifest["format_version"] != 1:
        raise CheckError("manifest format_version must be 1")
    top_name = _manifest_string(manifest.get("top_cell"), "top_cell")
    if any(character.isspace() for character in top_name) or any(character in top_name for character in "/\\:"):
        raise CheckError("top_cell must be a cell-safe name without whitespace or /\\:")
    assets = manifest.get("assets", [])
    if not isinstance(assets, list) or any(not isinstance(asset, dict) for asset in assets):
        raise CheckError("assets must be an array of objects")
    keepouts = manifest.get("keepouts", [])
    if not isinstance(keepouts, list) or any(not isinstance(item, dict) for item in keepouts):
        raise CheckError("keepouts must be an array of objects")
    for key in ("top_boundary", "seal_ring_geometry"):
        if key in manifest and manifest[key] is not None and not isinstance(manifest[key], dict):
            raise CheckError(f"{key} must be an object")
    if "scope_note" in manifest and not isinstance(manifest["scope_note"], str):
        raise CheckError("scope_note must be a string")
    return top_name


def _run_check(db: Any, gds_path: Path, manifest_path: Path) -> dict[str, Any]:
    manifest = _load_json(manifest_path)
    top_name = _validate_manifest(manifest)
    layout = _read_layout(db, gds_path, "submitted top")
    requested = layout.cell_by_name(top_name) if layout.has_cell(top_name) else None
    top_names = sorted(cell.name for cell in layout.top_cells())
    checks: list[dict[str, Any]] = []
    if requested is None:
        checks.append({"name": "top_cell", "status": "missing", "detail": f"requested top cell {top_name!r} is absent"})
        reachable: dict[str, Any] = {}
    else:
        top = layout.cell(requested)
        is_top = any(cell.cell_index() == requested for cell in layout.top_cells())
        checks.append({
            "name": "top_cell",
            "status": "present" if is_top else "failed",
            "detail": f"requested cell {top_name!r} is a top cell" if is_top else f"requested cell {top_name!r} exists but is not a top cell",
            "available_top_cells": top_names,
        })
        reachable = _reachable_cells(top, layout)
        checks.append(_top_geometry(top, layout))
        checks.append(_top_boundary_check(db, layout, top, manifest))
        checks.append(_seal_ring_check(db, layout, top, reachable, manifest))
        checks.extend(_keepout_checks(db, layout, top, manifest))

    source_layouts: dict[Path, Any] = {}
    for asset in sorted(manifest.get("assets", []), key=_asset_sort_key):
        checks.append(_asset_check(db, manifest_path, reachable, asset, source_layouts))
    checks.sort(key=lambda item: (
        {"top_cell": 0, "top_geometry": 1, "top_boundary": 2, "seal_ring_geometry": 3}.get(item.get("name"), 4),
        str(item.get("scope", "")).casefold(),
        str(item.get("role", "")).casefold(),
        str(item.get("name", "")).casefold(),
        str(item.get("cell", "")).casefold(),
    ))
    missing = [
        {key: check[key] for key in ("name", "role", "cell", "detail") if key in check}
        for check in checks
        if check["status"] in {"missing", "failed"}
    ]
    result = {
        "format_version": 1,
        "status": "failed" if missing else "passed",
        "gds": str(gds_path),
        "manifest": str(manifest_path),
        "top_cell": top_name,
        "top_cells_in_gds": top_names,
        "checks": checks,
        "missing_required": missing,
    }
    if manifest.get("scope_note"):
        result["scope_note"] = manifest["scope_note"]
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Check a submitted MPW top GDS against an explicit JSON manifest.")
    parser.add_argument("--gds", required=True, help="submitted top-level GDS")
    parser.add_argument("--manifest", required=True, help="JSON requirements manifest")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    gds_path = Path(args.gds).expanduser().resolve()
    manifest_path = Path(args.manifest).expanduser().resolve()
    try:
        import klayout.db as db
    except ImportError as exc:
        print(json.dumps({"status": "error", "error": f"klayout.db is required; run inside the configured nix-shell: {exc}"}, indent=2, sort_keys=True))
        return 2
    try:
        result = _run_check(db, gds_path, manifest_path)
    except (CheckError, OSError, RuntimeError, ValueError, TypeError, KeyError) as exc:
        result = {"status": "error", "gds": str(gds_path), "manifest": str(manifest_path), "error": str(exc)}
        print(json.dumps(result, indent=2, sort_keys=True))
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
