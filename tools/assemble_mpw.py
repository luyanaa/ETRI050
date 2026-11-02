#!/usr/bin/env python3
"""Assemble core GDS inputs and optional MPW references into a new top cell."""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any


class AssemblyError(Exception):
    """An invalid input or unsafe assembly condition."""


@dataclass
class AssemblyInput:
    role: str
    path: Path
    layout: Any
    source_cell: Any
    destination_cell: str
    x_um: Decimal
    y_um: Decimal
    rotation_deg: int
    flatten: bool = False
    name: str | None = None


def _cell_name_is_valid(name: str) -> bool:
    return bool(name) and name.strip() == name and not any(ch.isspace() for ch in name) and not any(
        ch in name for ch in "/\\:"
    )


def _parse_coordinate(value: str, label: str) -> Decimal:
    text = value.strip()
    if text.casefold().endswith("um"):
        text = text[:-2].strip()
    try:
        number = Decimal(text)
    except InvalidOperation as exc:
        raise AssemblyError(f"invalid {label} coordinate {value!r}; coordinates are in microns") from exc
    if not number.is_finite():
        raise AssemblyError(f"invalid {label} coordinate {value!r}; coordinates must be finite")
    return number


def _parse_rotation(value: str) -> int:
    text = value.strip().casefold()
    if text.startswith("r"):
        text = text[1:]
    try:
        angle = Decimal(text)
    except InvalidOperation as exc:
        raise AssemblyError(f"invalid rotation {value!r}; use 0, 90, 180, or 270 degrees") from exc
    if not angle.is_finite() or angle != angle.to_integral_value() or int(angle) not in (0, 90, 180, 270):
        raise AssemblyError(f"invalid rotation {value!r}; use 0, 90, 180, or 270 degrees")
    return int(angle)


def _resolve_input_path(value: str, label: str) -> Path:
    path = Path(value).expanduser()
    try:
        resolved = path.resolve(strict=True)
    except OSError as exc:
        raise AssemblyError(f"{label} does not exist: {path}") from exc
    if not resolved.is_file():
        raise AssemblyError(f"{label} is not a file: {resolved}")
    return resolved


def _parse_core(value: str) -> tuple[str, Path, Decimal, Decimal, int]:
    if "=" not in value:
        raise AssemblyError(f"invalid --core {value!r}; expected NAME=PATH:XUM:YUM[:ROT]")
    name, placement = value.split("=", 1)
    if not _cell_name_is_valid(name):
        raise AssemblyError(f"invalid core name {name!r}; use a non-empty cell-safe name without spaces or /\\:")

    fields = placement.rsplit(":", 3)
    if len(fields) == 4:
        path_text, x_text, y_text, rotation_text = fields
        rotation = _parse_rotation(rotation_text)
    elif len(fields) == 3:
        path_text, x_text, y_text = fields
        rotation = 0
    else:
        raise AssemblyError(f"invalid --core {value!r}; expected NAME=PATH:XUM:YUM[:ROT]")
    if not path_text:
        raise AssemblyError(f"invalid --core {value!r}; source path is empty")
    path = _resolve_input_path(path_text, "core GDS")
    return name, path, _parse_coordinate(x_text, "X"), _parse_coordinate(y_text, "Y"), rotation


def _parse_reference(value: str, label: str) -> tuple[Path, str | None]:
    expanded = Path(value).expanduser()
    if expanded.is_file():
        return _resolve_input_path(value, label), None

    path_text, separator, cell_name = value.rpartition(":")
    if separator and path_text and cell_name:
        candidate = Path(path_text).expanduser()
        if candidate.is_file():
            if not _cell_name_is_valid(cell_name):
                raise AssemblyError(f"invalid {label} cell name {cell_name!r}")
            return _resolve_input_path(path_text, label), cell_name

    raise AssemblyError(f"{label} does not exist: {expanded}; use PATH[:CELL]")


def _is_12t_path(path: Path) -> bool:
    return any("12t" in component.casefold() for component in path.parts)


def _read_layout(db: Any, path: Path, label: str) -> Any:
    layout = db.Layout()
    try:
        layout.read(str(path))
    except Exception as exc:
        raise AssemblyError(f"cannot read {label} GDS {path}: {exc}") from exc
    if not list(layout.each_cell()):
        raise AssemblyError(f"{label} GDS contains no cells: {path}")
    return layout


def _find_cell(layout: Any, name: str) -> Any | None:
    if not layout.has_cell(name):
        return None
    return layout.cell(layout.cell_by_name(name))


def _choose_cell(layout: Any, requested: str | None, fallback_name: str | None, label: str) -> Any:
    if requested is not None:
        cell = _find_cell(layout, requested)
        if cell is None:
            raise AssemblyError(f"{label} cell {requested!r} was not found in the GDS")
        return cell

    if fallback_name is not None:
        cell = _find_cell(layout, fallback_name)
        if cell is not None:
            return cell

    tops = list(layout.top_cells())
    if len(tops) != 1:
        names = ", ".join(sorted(cell.name for cell in tops)) or "none"
        hint = f"; select a cell with {label} PATH:CELL" if label != "core" else "; use a core NAME matching a cell"
        raise AssemblyError(f"{label} GDS has {len(tops)} top cells ({names}){hint}")
    return tops[0]


def _subtree_cells(root: Any, layout: Any) -> list[Any]:
    cells: dict[int, Any] = {}
    pending = [root]
    while pending:
        cell = pending.pop()
        index = cell.cell_index()
        if index in cells:
            continue
        cells[index] = cell
        children = {inst.cell_index for inst in cell.each_inst()}
        pending.extend(layout.cell(child_index) for child_index in sorted(children, reverse=True))
    return sorted(cells.values(), key=lambda cell: (cell.name.casefold(), cell.name))


def _prepare_inputs(db: Any, args: argparse.Namespace) -> list[AssemblyInput]:
    prepared: list[AssemblyInput] = []
    core_names: set[str] = set()
    parsed_cores = [_parse_core(value) for value in args.core]
    for name, _, _, _, _ in parsed_cores:
        if name in core_names:
            raise AssemblyError(f"duplicate core placement name: {name!r}")
        core_names.add(name)

    parsed_references: list[tuple[str, Path, str | None, bool]] = []
    if args.frame:
        path, cell_name = _parse_reference(args.frame, "frame")
        parsed_references.append(("frame", path, cell_name, args.flatten_frame))
    if args.pad:
        path, cell_name = _parse_reference(args.pad, "pad")
        parsed_references.append(("pad", path, cell_name, args.flatten_pad))

    for role, path, cell_name, flatten in parsed_references:
        layout = _read_layout(db, path, role)
        source_cell = _choose_cell(layout, cell_name, None, role)
        if flatten:
            source_cell.flatten(-1, True)
        prepared.append(
            AssemblyInput(
                role=role,
                path=path,
                layout=layout,
                source_cell=source_cell,
                destination_cell=source_cell.name,
                x_um=Decimal(0),
                y_um=Decimal(0),
                rotation_deg=0,
                flatten=flatten,
            )
        )

    for name, path, x_um, y_um, rotation_deg in sorted(parsed_cores, key=lambda item: (item[0].casefold(), item[0])):
        layout = _read_layout(db, path, f"core {name}")
        source_cell = _choose_cell(layout, None, name, "core")
        prepared.append(
            AssemblyInput(
                role="core",
                path=path,
                layout=layout,
                source_cell=source_cell,
                destination_cell=name,
                x_um=x_um,
                y_um=y_um,
                rotation_deg=rotation_deg,
                name=name,
            )
        )
    return prepared


def _check_destination_collisions(inputs: list[AssemblyInput], top_name: str) -> None:
    claimed: dict[str, AssemblyInput] = {}
    for item in inputs:
        for source_cell in _subtree_cells(item.source_cell, item.layout):
            destination_name = item.destination_cell if source_cell.cell_index() == item.source_cell.cell_index() else source_cell.name
            if destination_name == top_name:
                raise AssemblyError(f"destination cell collision: imported cell {destination_name!r} is also the requested top")
            previous = claimed.get(destination_name)
            if previous is not None:
                raise AssemblyError(
                    f"duplicate destination cell collision {destination_name!r}: "
                    f"{previous.path} and {item.path}"
                )
            claimed[destination_name] = item


def _common_dbu(inputs: list[AssemblyInput]) -> float:
    values = [Decimal(str(item.layout.dbu)) for item in inputs]
    values.extend(abs(value) for item in inputs for value in (item.x_um, item.y_um) if value)
    exponent = min(value.as_tuple().exponent for value in values)
    unit = Decimal(1).scaleb(exponent)
    common_integer = 0
    for value in values:
        integer = int(value / unit)
        if integer:
            common_integer = math.gcd(common_integer, abs(integer))
    if common_integer == 0:
        raise AssemblyError("could not determine an output database unit")
    return float(unit * common_integer)


def _source_manifest(item: AssemblyInput) -> dict[str, Any]:
    return {
        "role": item.role,
        "path": str(item.path),
        "source_cell": item.source_cell.name,
        "destination_cell": item.destination_cell,
        "flattened": item.flatten,
    }


def _placement_manifest(item: AssemblyInput) -> dict[str, Any]:
    return {
        "name": item.name or item.destination_cell,
        "role": item.role,
        "source": str(item.path),
        "source_cell": item.source_cell.name,
        "destination_cell": item.destination_cell,
        "x_um": float(item.x_um),
        "y_um": float(item.y_um),
        "rotation_deg": item.rotation_deg,
    }


def _write_gds(layout: Any, output: Path) -> None:
    fd, temporary_name = tempfile.mkstemp(prefix=f".{output.name}.", suffix=".tmp.gds", dir=output.parent)
    os.close(fd)
    temporary = Path(temporary_name)
    try:
        layout.write(str(temporary))
        if not temporary.is_file() or temporary.stat().st_size == 0:
            raise AssemblyError("KLayout did not create a non-empty GDS output")
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)


def _atomic_write_json(path: Path, data: dict[str, Any]) -> None:
    fd, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2, sort_keys=True)
            stream.write("\n")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _count_cell_shapes(layout: Any, cell: Any) -> int:
    return sum(cell.shapes(layer_index).size() for layer_index in layout.layer_indexes())


def _instance_counts(cell: Any) -> tuple[int, int]:
    arrays = 0
    placements = 0
    for instance in cell.each_inst():
        arrays += 1
        placements += max(1, instance.na) * max(1, instance.nb)
    return arrays, placements


def _readback_check(db: Any, output: Path, requested_top: str) -> dict[str, Any]:
    layout = _read_layout(db, output, "generated output")
    top_cell = _find_cell(layout, requested_top)
    if top_cell is None:
        raise AssemblyError(f"generated GDS does not contain requested top cell {requested_top!r}")
    top_cells = list(layout.top_cells())
    if all(cell.cell_index() != top_cell.cell_index() for cell in top_cells):
        raise AssemblyError(f"requested cell {requested_top!r} is not a top cell in generated GDS")
    all_arrays = 0
    all_placements = 0
    for cell in layout.each_cell():
        arrays, placements = _instance_counts(cell)
        all_arrays += arrays
        all_placements += placements
    top_arrays, top_placements = _instance_counts(top_cell)
    return {
        "status": "passed",
        "cell_count": len(list(layout.each_cell())),
        "top_cell_count": len(top_cells),
        "top_cells": sorted(cell.name for cell in top_cells),
        "top_instance_arrays": top_arrays,
        "top_instance_placements": top_placements,
        "instance_arrays": all_arrays,
        "instance_placements": all_placements,
        "top_direct_shape_count": _count_cell_shapes(layout, top_cell),
    }


def _run_deck(
    kind: str,
    deck: Path,
    output: Path,
    top: str,
    klayout_executable: str,
    lvl_reference: Path | None = None,
) -> dict[str, Any]:
    if kind == "lvl":
        command = [sys.executable, str(deck), "--ref", str(lvl_reference), "--test", str(output), "--top", top]
        report = None
    else:
        report = Path(f"{output}.{kind}.lyrdb")
        command = [
            klayout_executable,
            "-b",
            "-r",
            str(deck),
            "-rd",
            f"gdsfile={output}",
            "-rd",
            f"topcell={top}",
            "-rd",
            f"resultsfile={report}",
        ]
    result: dict[str, Any] = {
        "kind": kind,
        "deck": str(deck),
        "command": command,
        "report": str(report) if report else None,
        "status": "failed",
        "return_code": None,
        "error": None,
    }
    try:
        completed = subprocess.run(command, check=False, capture_output=True, text=True)
    except OSError as exc:
        result["error"] = str(exc)
        return result
    result["return_code"] = completed.returncode
    result["status"] = "completed" if completed.returncode == 0 else "failed"
    if completed.returncode != 0:
        result["error"] = f"check process exited with return code {completed.returncode}"
    if completed.stdout:
        result["stdout"] = completed.stdout[-4000:]
    if completed.stderr:
        result["stderr"] = completed.stderr[-4000:]
    return result


def _output_paths(args: argparse.Namespace) -> tuple[Path, Path, list[Path]]:
    output = Path(args.output).expanduser().resolve()
    manifest = Path(f"{output}.manifest.json")
    reports: list[Path] = []
    if args.drc_deck:
        reports.append(Path(f"{output}.drc.lyrdb"))
    if args.ant_deck:
        reports.append(Path(f"{output}.ant.lyrdb"))
    return output, manifest, reports


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Merge core GDS hierarchy and optional MPW references into a placed top cell."
    )
    parser.add_argument("--output", required=True, help="output GDS path")
    parser.add_argument("--top", required=True, help="name of the new top cell")
    parser.add_argument(
        "--core",
        action="append",
        required=True,
        metavar="NAME=PATH:XUM:YUM[:ROT]",
        help="core GDS input and placement in microns; may be repeated",
    )
    parser.add_argument("--frame", metavar="PATH[:CELL]", help="optional frame GDS reference (placed at 0,0)")
    parser.add_argument("--pad", metavar="PATH[:CELL]", help="optional pad GDS reference (placed at 0,0)")
    parser.add_argument("--flatten-frame", action="store_true", help="flatten the selected frame reference cell")
    parser.add_argument("--flatten-pad", action="store_true", help="flatten the selected pad reference cell")
    parser.add_argument("--include-12t", action="store_true", help="allow source paths containing 12T")
    parser.add_argument("--force", action="store_true", help="allow replacing the GDS, manifest, and check reports")
    parser.add_argument("--check", action="store_true", help="read back the GDS and run only supplied check decks")
    parser.add_argument("--drc-deck", metavar="PATH", help="explicit KLayout DRC deck to run with --check")
    parser.add_argument("--ant-deck", metavar="PATH", help="explicit KLayout antenna deck to run with --check")
    parser.add_argument("--lvl-deck", metavar="PATH", help="explicit LVL Python script to run with --check")
    parser.add_argument("--lvl-ref", metavar="PATH", help="reference GDS required when --lvl-deck is supplied")
    parser.add_argument("--klayout", default="klayout", help="KLayout executable for DRC/ANT decks (default: %(default)s)")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not _cell_name_is_valid(args.top):
        parser.error("--top must be a non-empty cell-safe name without spaces or /\\:")
    if args.flatten_frame and not args.frame:
        parser.error("--flatten-frame requires --frame")
    if args.flatten_pad and not args.pad:
        parser.error("--flatten-pad requires --pad")
    if args.lvl_ref and not args.lvl_deck:
        parser.error("--lvl-ref requires --lvl-deck")
    if args.lvl_deck and not args.lvl_ref:
        parser.error("--lvl-deck requires --lvl-ref")
    if (args.drc_deck or args.ant_deck or args.lvl_deck) and not args.check:
        parser.error("deck paths require --check")

    try:
        output, manifest_path, report_paths = _output_paths(args)
        inputs_paths = [_parse_core(value)[1] for value in args.core]
        if args.frame:
            inputs_paths.append(_parse_reference(args.frame, "frame")[0])
        if args.pad:
            inputs_paths.append(_parse_reference(args.pad, "pad")[0])
        if args.lvl_ref:
            inputs_paths.append(_resolve_input_path(args.lvl_ref, "LVL reference GDS"))
        deck_paths: dict[str, Path] = {}
        for key in ("drc", "ant", "lvl"):
            value = getattr(args, f"{key}_deck")
            if value:
                deck_paths[key] = _resolve_input_path(value, f"{key.upper()} deck")
        if not args.include_12t:
            excluded = [path for path in inputs_paths if _is_12t_path(path)]
            if excluded:
                raise AssemblyError(
                    "12T source paths are excluded by default; pass --include-12t to opt in: "
                    + ", ".join(str(path) for path in excluded)
                )
        if not output.parent.exists():
            output.parent.mkdir(parents=True, exist_ok=True)
        if not output.parent.is_dir():
            raise AssemblyError(f"output parent is not a directory: {output.parent}")
        if output.exists() and output.is_dir():
            raise AssemblyError(f"output path is a directory: {output}")
        if not args.force:
            existing = [path for path in [output, manifest_path, *report_paths] if path.exists()]
            if existing:
                raise AssemblyError(
                    "output already exists; pass --force to replace: " + ", ".join(str(path) for path in existing)
                )
        resolved_protected = {path.resolve() for path in [output, manifest_path, *report_paths]}
        collisions = [path for path in inputs_paths if path.resolve() in resolved_protected]
        if collisions:
            raise AssemblyError("an output or report path would overwrite an input GDS: " + ", ".join(map(str, collisions)))
    except (AssemblyError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    try:
        import klayout.db as db
    except ImportError as exc:
        print(f"error: klayout.db is required to assemble GDS: {exc}", file=sys.stderr)
        return 1

    try:
        inputs = _prepare_inputs(db, args)
        _check_destination_collisions(inputs, args.top)
        output_layout = db.Layout()
        output_layout.dbu = _common_dbu(inputs)
        top_cell = output_layout.create_cell(args.top)
        placements: list[dict[str, Any]] = []
        for item in inputs:
            destination_cell = output_layout.create_cell(item.destination_cell)
            destination_cell.copy_tree(item.source_cell)
            transform = db.DTrans(item.rotation_deg // 90, False, float(item.x_um), float(item.y_um))
            top_cell.insert(db.DCellInstArray(destination_cell, transform))
            placements.append(_placement_manifest(item))
        _write_gds(output_layout, output)
    except (AssemblyError, OSError, RuntimeError, ValueError) as exc:
        print(f"error: assembly failed: {exc}", file=sys.stderr)
        return 1

    checks: dict[str, Any] = {
        "requested": args.check,
        "status": "not_run",
        "readback": None,
        "decks": [],
    }
    result_code = 0
    if args.check:
        try:
            checks["readback"] = _readback_check(db, output, args.top)
            checks["status"] = "passed"
        except (AssemblyError, RuntimeError, OSError, ValueError) as exc:
            checks["status"] = "failed"
            checks["readback"] = {"status": "failed", "error": str(exc)}
            result_code = 1

        if checks["readback"]["status"] == "passed":
            for kind in ("drc", "ant", "lvl"):
                deck = deck_paths.get(kind)
                if deck is None:
                    continue
                if kind in ("drc", "ant") and not args.force and Path(f"{output}.{kind}.lyrdb").exists():
                    check = {
                        "kind": kind,
                        "deck": str(deck),
                        "status": "failed",
                        "return_code": None,
                        "error": f"check report already exists; pass --force to replace: {output}.{kind}.lyrdb",
                    }
                else:
                    check = _run_deck(
                        kind,
                        deck,
                        output,
                        args.top,
                        args.klayout,
                        _resolve_input_path(args.lvl_ref, "LVL reference GDS") if kind == "lvl" else None,
                    )
                checks["decks"].append(check)
                if check["status"] != "completed":
                    checks["status"] = "failed"
                    result_code = 1
        else:
            for kind, deck in deck_paths.items():
                checks["decks"].append(
                    {"kind": kind, "deck": str(deck), "status": "not_run", "error": "output read-back failed"}
                )

    manifest = {
        "format_version": 1,
        "output": str(output),
        "top": args.top,
        "dbu_um": output_layout.dbu,
        "sources": [_source_manifest(item) for item in inputs],
        "placements": placements,
        "checks": checks,
    }
    try:
        _atomic_write_json(manifest_path, manifest)
    except OSError as exc:
        print(f"error: cannot write assembly manifest {manifest_path}: {exc}", file=sys.stderr)
        return 1

    instance_count = checks["readback"].get("top_instance_arrays") if checks["readback"] else None
    print(f"Wrote {output} with top cell {args.top}.")
    if checks["readback"] and checks["readback"]["status"] == "passed":
        print(
            "Check read-back: "
            f"{checks['readback']['cell_count']} cells, "
            f"{checks['readback']['top_cell_count']} top cell(s), "
            f"{instance_count} top instance array(s)."
        )
    for check in checks["decks"]:
        print(f"{check['kind'].upper()} check: {check['status']}" + (f" ({check['error']})" if check.get("error") else ""))
    print(f"Manifest: {manifest_path}")
    return result_code


if __name__ == "__main__":
    raise SystemExit(main())
