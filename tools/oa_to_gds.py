#!/usr/bin/env python3
"""Convert authorized ETRI050 OpenAccess layout views to per-cell GDS files."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

DEFAULT_FOAHANDLER = "/tmp/foaHandler/foaHandler.exe"


def _sort_key(path: Path) -> tuple[str, str]:
    value = path.as_posix()
    return value.casefold(), value


def _absolute(path: str | Path) -> Path:
    return Path(path).expanduser().absolute()


def discover_layouts(roots: list[str]) -> tuple[list[Path], list[dict[str, str]]]:
    """Return sorted, deduplicated layout.oa inputs and errors for unusable roots."""
    root_paths = sorted({_absolute(root) for root in roots}, key=_sort_key)
    found: set[Path] = set()
    errors: list[dict[str, str]] = []
    for root in root_paths:
        if not root.exists():
            errors.append({"path": str(root), "error": "input path does not exist"})
            continue
        if root.is_file():
            found.add(root)
            continue
        if not root.is_dir():
            errors.append({"path": str(root), "error": "input path is not a file or directory"})
            continue
        layouts = [root] if root.name == "layout.oa" else sorted(
            (path for path in root.rglob("layout.oa") if path.is_file() or path.is_dir()),
            key=_sort_key,
        )
        if not layouts:
            errors.append({"path": str(root), "error": "no layout.oa inputs found under directory"})
            continue
        found.update(path.absolute() for path in layouts)
    return sorted(found, key=_sort_key), sorted(errors, key=lambda item: _sort_key(Path(item["path"])))


def cell_name_for(source: Path) -> str:
    """Infer a cell name from the conventional cell/layout/layout.oa path."""
    if source.name == "layout.oa":
        if source.parent.name.casefold() == "layout":
            return source.parent.parent.name or "cell"
        return source.parent.name or "cell"
    return source.stem or source.parent.name or "cell"


def safe_stem(cell_name: str) -> str:
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", cell_name).strip("._")
    return stem or "cell"


def output_stems(sources: list[Path]) -> dict[Path, str]:
    """Make deterministic output names, suffixing duplicate cell names."""
    groups: dict[str, list[Path]] = defaultdict(list)
    for source in sources:
        groups[safe_stem(cell_name_for(source))].append(source)
    names: dict[Path, str] = {}
    claimed: set[str] = set()
    for base in sorted(groups, key=lambda value: (value.casefold(), value)):
        group = sorted(groups[base], key=_sort_key)
        for source in group:
            candidate = base if len(group) == 1 else f"{base}--{hashlib.sha256(source.as_posix().encode('utf-8')).hexdigest()[:8]}"
            if candidate.casefold() in claimed:
                digest = hashlib.sha256(source.as_posix().encode("utf-8")).hexdigest()
                candidate = f"{base}--{digest[:16]}"
                suffix = 2
                while candidate.casefold() in claimed:
                    candidate = f"{base}--{digest[:16]}-{suffix}"
                    suffix += 1
            claimed.add(candidate.casefold())
            names[source] = candidate
    return names


def is_12t_path(source: Path) -> bool:
    """Conservatively identify any path component naming the 12T library."""
    return any("12t" in part.casefold() for part in source.parts)


def scratch_path(output_path: Path) -> Path:
    return output_path.with_name(f".{output_path.stem}.oa_to_gds.tmp.gds")


def make_entry(source: Path, stem: str, output_dir: Path, handler: str, include_12t: bool) -> dict[str, Any]:
    output_path = output_dir / f"{stem}.gds"
    log_path = output_dir / "logs" / f"{stem}.log"
    command = [handler, "-gds", "-o", str(scratch_path(output_path)), str(source)]
    excluded = is_12t_path(source) and not include_12t
    return {
        "input_path": str(source),
        "cell_name": cell_name_for(source),
        "status": "unsupported" if excluded else "failed",
        "command": command,
        "return_code": None,
        "output_path": str(output_path),
        "log_path": str(log_path),
        "hierarchy_preserved": False,
        "stream_layer_mapping_validated": False,
        "geometry_completeness_validated": False,
        "error": "excluded 12T standard-cell library by default" if excluded else None,
    }


def _write_skip_log(log_path: Path, message: str, force: bool) -> None:
    if log_path.exists() and not force:
        return
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(message.rstrip() + "\n", encoding="utf-8")


def _record_skip(entry: dict[str, Any], message: str, force: bool) -> None:
    entry["error"] = message
    try:
        _write_skip_log(Path(entry["log_path"]), message, force)
    except OSError as exc:
        entry["error"] += f"; could not write log: {exc}"


def _validate_binary_gds(path: Path) -> None:
    """Reject text dumps and files without a plausible binary GDS record header."""
    with path.open("rb") as stream:
        prefix = stream.read(7)
    if prefix[:7] == b"HEADER\n":
        raise ValueError("foaHandler emitted ASCII GDS-style text, not binary GDS")
    if len(prefix) < 4:
        raise ValueError("output is too short to contain a binary GDS record header")
    record_size = int.from_bytes(prefix[:2], "big")
    if record_size < 4 or prefix[2:4] != b"\x00\x02":
        raise ValueError("output does not begin with a binary GDS HEADER record")
    if path.stat().st_size < record_size:
        raise ValueError("binary GDS HEADER record is truncated")


def run_entry(entry: dict[str, Any], force: bool) -> None:
    output_path = Path(entry["output_path"])
    log_path = Path(entry["log_path"])
    temporary_output = scratch_path(output_path)
    if output_path.is_dir():
        _record_skip(entry, "output path is an existing directory", force)
        return
    if output_path.exists() and not force:
        _record_skip(entry, "output already exists; pass --force to overwrite", force)
        return
    if log_path.exists() and not force:
        entry["error"] = "log already exists; pass --force to overwrite"
        return
    if temporary_output.is_dir():
        _record_skip(entry, "temporary output path is an existing directory", force)
        return
    if temporary_output.exists():
        if not force:
            _record_skip(entry, "temporary output already exists; pass --force to replace", force)
            return
        try:
            temporary_output.unlink()
        except OSError as exc:
            _record_skip(entry, f"cannot replace temporary output: {exc}", force)
            return
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("w", encoding="utf-8") as log_file:
            log_file.write("Command: " + shlex.join(entry["command"]) + "\n\n")
            try:
                completed = subprocess.run(entry["command"], stdout=log_file, stderr=subprocess.STDOUT, check=False)
            except OSError as exc:
                entry["error"] = f"could not run foaHandler: {exc}"
                log_file.write(entry["error"] + "\n")
                return
            entry["return_code"] = completed.returncode
            if completed.returncode != 0:
                entry["error"] = f"foaHandler exited with return code {completed.returncode}"
            elif not temporary_output.is_file():
                entry["error"] = "foaHandler returned success but did not create the GDS output"
            else:
                try:
                    _validate_binary_gds(temporary_output)
                    if not entry["stream_layer_mapping_validated"] or not entry["geometry_completeness_validated"]:
                        raise ValueError("ETRI stream-layer mapping and geometry completeness are not independently validated")
                    os.replace(temporary_output, output_path)
                except (OSError, ValueError) as exc:
                    entry["error"] = f"could not validate foaHandler output: {exc}"
                else:
                    entry["status"] = "converted"
                    entry["error"] = None
            if entry["status"] != "converted":
                log_file.write("\nConversion failed: " + entry["error"] + "\n")
        if entry["status"] != "converted" and temporary_output.is_file():
            try:
                temporary_output.unlink()
            except OSError as exc:
                entry["error"] += f"; could not remove temporary output: {exc}"
    except OSError as exc:
        entry["error"] = f"could not write conversion log: {exc}"


def print_plan(entries: list[dict[str, Any]], errors: list[dict[str, str]], force: bool) -> int:
    for error in errors:
        print(f"Input error: {error['path']}: {error['error']}", file=sys.stderr)
    plan_failed = bool(errors)
    for entry in entries:
        if entry["status"] == "unsupported":
            print(f"Unsupported (12T exclusion): {entry['input_path']}")
            continue
        output_path = Path(entry["output_path"])
        log_path = Path(entry["log_path"])
        temp_path = scratch_path(output_path)
        if output_path.is_dir():
            print(f"Would fail: {output_path} is an existing directory")
            plan_failed = True
        elif not force and output_path.exists():
            print(f"Would fail: {output_path} already exists (use --force)")
            plan_failed = True
        elif not force and log_path.exists():
            print(f"Would fail: {log_path} already exists (use --force)")
            plan_failed = True
        elif temp_path.is_dir():
            print(f"Would fail: {temp_path} is an existing directory")
            plan_failed = True
        elif not force and temp_path.exists():
            print(f"Would fail: {temp_path} already exists (use --force)")
            plan_failed = True
        else:
            print("Would run: " + shlex.join(entry["command"]))
    return 1 if plan_failed else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=(
        "Convert discovered OpenAccess layout.oa views to per-cell output with foaHandler. "
        "Hierarchy, geometry completeness, and ETRI stream-layer mapping are not validated by this tool."
    ))
    parser.add_argument("inputs", nargs="+", help="OA file or directory tree to scan")
    parser.add_argument("--output-dir", "-O", default="oa_to_gds_out", help="directory for per-cell GDS files, logs, and manifest")
    parser.add_argument("--manifest", help="manifest JSON path (default: <output-dir>/manifest.json)")
    parser.add_argument("--foahandler", default=DEFAULT_FOAHANDLER, help=f"foaHandler executable (default: {DEFAULT_FOAHANDLER})")
    parser.add_argument("--force", action="store_true", help="allow replacing existing outputs, logs, and manifest")
    parser.add_argument("--dry-run", action="store_true", help="print the conversion plan without writing files")
    parser.add_argument("--include-12t", action="store_true", help="override the default exclusion of paths containing a 12T component")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    sources, discovery_errors = discover_layouts(args.inputs)
    output_dir = _absolute(args.output_dir)
    manifest_path = _absolute(args.manifest) if args.manifest else output_dir / "manifest.json"
    stems = output_stems(sources)
    entries = [make_entry(source, stems[source], output_dir, args.foahandler, args.include_12t) for source in sources]
    protected_paths = {Path(entry["output_path"]) for entry in entries}
    protected_paths.update(Path(entry["log_path"]) for entry in entries)
    protected_paths.update(scratch_path(Path(entry["output_path"])) for entry in entries)
    if manifest_path in protected_paths:
        print("error: manifest path collides with a planned output or log", file=sys.stderr)
        return 2
    if manifest_path in sources or manifest_path in protected_paths:
        print("error: manifest path must not overwrite an input OA path", file=sys.stderr)
        return 2
    if protected_paths.intersection(sources):
        print("error: a planned output or log would overwrite an input OA path", file=sys.stderr)
        return 2
    if args.dry_run:
        if manifest_path.exists() and not args.force:
            print(f"Would fail: manifest already exists: {manifest_path} (use --force)", file=sys.stderr)
            return 1
        return print_plan(entries, discovery_errors, args.force)
    if manifest_path.exists() and not args.force:
        print(f"error: manifest already exists: {manifest_path}; pass --force to overwrite", file=sys.stderr)
        return 1
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        if not output_dir.is_dir():
            raise OSError(f"output path is not a directory: {output_dir}")
    except OSError as exc:
        print(f"error: cannot prepare output directory: {exc}", file=sys.stderr)
        return 1
    for entry in entries:
        if entry["status"] != "unsupported":
            run_entry(entry, args.force)
    manifest = {
        "format_version": 1,
        "input_roots": sorted({_absolute(root).as_posix() for root in args.inputs}),
        "entries": entries,
        "discovery_errors": discovery_errors,
    }
    try:
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except OSError as exc:
        print(f"error: cannot write manifest {manifest_path}: {exc}", file=sys.stderr)
        return 1
    failures = [entry for entry in entries if entry["status"] not in {"converted", "unsupported"}]
    print(f"Converted {len(entries) - len(failures)} / {len(entries)} OA layout views")
    print(f"Manifest: {manifest_path}")
    return 1 if failures or discovery_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
