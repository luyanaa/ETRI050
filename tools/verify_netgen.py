#!/usr/bin/env python3
"""ETRI050 Netgen LVS comparison API and standalone CLI.

Inputs are SPICE subcircuit netlists containing ETRI050 nmos4/pmos4,
PDIODE/NDIODE, P2RES/P2HRES, and PIPCAP devices. KLayout exported views with
numeric top-level net IDs are supported when the selected .SUBCKT is preceded
by one ``* pin <name>`` comment per formal port; only a separate comparison
view is normalized, while the raw netlist is left untouched.
Passive R/C multiplicity is expanded into equivalent devices only in a private view.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Iterable


ROOT = Path(__file__).resolve().parents[1]
SETUP = ROOT / "libs.tech" / "netgen" / "etri050_setup.tcl"
_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_$]*$")
_NUMERIC_NODE = re.compile(r"^[0-9]+$")
_NUMBER = re.compile(
    r"^([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)([A-Za-z]*)$"
)
_SCALE = {
    "": 1.0,
    "t": 1e12,
    "g": 1e9,
    "meg": 1e6,
    "k": 1e3,
    "m": 1e-3,
    "u": 1e-6,
    "n": 1e-9,
    "p": 1e-12,
    "f": 1e-15,
    "mil": 25.4e-6,
}


class NetlistError(ValueError):
    """An input cannot safely be compared under the ETRI050 contract."""


class ContractRejection(NetlistError):
    """A syntactically valid ETRI050 device violates a foundry constraint."""

@dataclass
class Record:
    text: str
    line_number: int
    raw_indices: list[int]


@dataclass
class Circuit:
    name: str
    ports: list[str]
    header: Record
    end: Record | None = None
    elements: list[Record] = field(default_factory=list)


@dataclass
class Netlist:
    path: Path
    lines: list[str]
    circuits: dict[str, Circuit]


def _spice_number(value: str, description: str) -> float:
    """Parse a finite SPICE scalar using standard ETRI-relevant suffixes."""
    match = _NUMBER.fullmatch(value.strip())
    if not match:
        raise NetlistError("%s is not a numeric SPICE value: %r" % (description, value))
    suffix = match.group(2).casefold()
    if suffix not in _SCALE:
        raise NetlistError("%s has an unsupported SPICE suffix: %r" % (description, value))
    number = float(match.group(1)) * _SCALE[suffix]
    if not math.isfinite(number):
        raise NetlistError("%s must be finite" % description)
    return number


def _logical_records(lines: list[str]) -> list[Record]:
    records: list[Record] = []
    pending: Record | None = None
    for index, raw in enumerate(lines):
        stripped = raw.strip()
        if not stripped or stripped.startswith("*"):
            continue
        if stripped.startswith("+"):
            if pending is None:
                raise NetlistError("orphan SPICE continuation at line %d" % (index + 1))
            pending.text += " " + stripped[1:].strip()
            pending.raw_indices.append(index)
            continue
        if pending is not None:
            records.append(pending)
        pending = Record(stripped, index + 1, [index])
    if pending is not None:
        records.append(pending)
    return records


def _parse_netlist(path: Path) -> Netlist:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise NetlistError("cannot read SPICE input %s: %s" % (path, exc)) from exc
    lines = text.splitlines()
    records = _logical_records(lines)
    circuits: dict[str, Circuit] = {}
    active: Circuit | None = None
    for record in records:
        tokens = record.text.split()
        if not tokens:
            continue
        directive = tokens[0].casefold()
        if directive == ".subckt":
            if active is not None:
                raise NetlistError("nested .SUBCKT at line %d" % record.line_number)
            if len(tokens) < 2:
                raise NetlistError("malformed .SUBCKT at line %d" % record.line_number)
            key = tokens[1].casefold()
            if key in circuits:
                raise NetlistError("duplicate .SUBCKT definition %s" % tokens[1])
            active = Circuit(tokens[1], tokens[2:], record)
            circuits[key] = active
        elif directive == ".ends":
            if active is None:
                raise NetlistError(".ENDS without .SUBCKT at line %d" % record.line_number)
            if len(tokens) > 1 and tokens[1].casefold() != active.name.casefold():
                raise NetlistError(".ENDS %s does not close .SUBCKT %s" % (tokens[1], active.name))
            active.end = record
            active = None
        elif active is not None and not directive.startswith("."):
            active.elements.append(record)
    if active is not None:
        raise NetlistError(".SUBCKT %s has no matching .ENDS" % active.name)
    if not circuits:
        raise NetlistError("input contains no .SUBCKT definitions")
    return Netlist(path, lines, circuits)


def _parameter_map(tokens: list[str], start: int, record: Record) -> dict[str, str]:
    params: dict[str, str] = {}
    for token in tokens[start:]:
        if token.casefold() in ("params:", "param:"):
            continue
        if "=" not in token:
            continue
        key, value = token.split("=", 1)
        key = key.casefold()
        if not key or not value:
            raise NetlistError("malformed parameter %r at line %d" % (token, record.line_number))
        if key in params:
            raise NetlistError("duplicate parameter %s at line %d" % (key, record.line_number))
        params[key] = value
    return params


def _cell_instance(record: Record, netlist: Netlist) -> tuple[str, int, list[str]]:
    tokens = record.text.split()
    candidates = [index for index in range(2, len(tokens))
                  if tokens[index].casefold() in netlist.circuits]
    if not candidates:
        raise NetlistError("unresolved or unsupported subcircuit instance at line %d" % record.line_number)
    model_index = candidates[-1]
    model = tokens[model_index].casefold()
    formal_count = len(netlist.circuits[model].ports)
    actual_count = model_index - 1
    if actual_count != formal_count:
        raise NetlistError("subcircuit instance %s at line %d has %d nodes; %s requires %d" %
                           (tokens[0], record.line_number, actual_count,
                            netlist.circuits[model].name, formal_count))
    return model, model_index, tokens[1:model_index]


def _device_info(record: Record, netlist: Netlist) -> tuple[str, list[str], int]:
    tokens = record.text.split()
    prefix = tokens[0][0].upper()
    if prefix == "X":
        model, model_index, nodes = _cell_instance(record, netlist)
        return "X", nodes, model_index
    if prefix == "M":
        if len(tokens) < 6:
            raise NetlistError("malformed MOS instance at line %d" % record.line_number)
        model = tokens[5].casefold()
        if model not in ("nmos4", "pmos4"):
            raise NetlistError("unsupported MOS model %s at line %d" % (tokens[5], record.line_number))
        nodes = tokens[1:5]
        params = _parameter_map(tokens, 6, record)
        for key in ("w", "l"):
            if key not in params or _spice_number(params[key], "%s %s" % (tokens[0], key)) <= 0:
                raise NetlistError("MOS instance %s requires positive %s" % (tokens[0], key.upper()))
        _check_multiplicity(tokens[0], params, record)
        return "M", nodes, 6
    if prefix == "D":
        if len(tokens) < 4:
            raise NetlistError("malformed diode instance at line %d" % record.line_number)
        model = tokens[3].casefold()
        if model not in ("pdiode", "ndiode"):
            raise NetlistError("unsupported diode model %s at line %d" % (tokens[3], record.line_number))
        nodes = tokens[1:3]
        params = _parameter_map(tokens, 4, record)
        for key in ("w", "l"):
            if key not in params or _spice_number(params[key], "%s %s" % (tokens[0], key)) <= 0:
                raise NetlistError("diode instance %s requires positive %s" % (tokens[0], key.upper()))
        _check_multiplicity(tokens[0], params, record)
        return "D", nodes, 4
    # Magic-native resistors carry a model and foundry W/L, not a derived ohmic R token.
    if prefix == "R":
        if len(tokens) < 4:
            raise NetlistError("malformed resistor instance at line %d" % record.line_number)
        model = tokens[3].casefold()
        if model not in ("p2res", "p2hres"):
            raise NetlistError("unsupported resistor model/schema in native ETRI050 line %d" %
                               record.line_number)
        params = _parameter_map(tokens, 4, record)
        for key in ("w", "l"):
            if key not in params or _spice_number(params[key], "%s %s" % (tokens[0], key)) <= 0:
                raise NetlistError("resistor instance %s requires positive foundry %s geometry" %
                                   (tokens[0], key.upper()))
        _check_multiplicity(tokens[0], params, record)
        return "R", tokens[1:3], 4
    if prefix == "C":
        if len(tokens) < 5:
            raise NetlistError("capacitor instance at line %d must include a value and ETRI050 model" %
                               record.line_number)
        capacitance = _spice_number(tokens[3], "%s capacitance" % tokens[0])
        if capacitance <= 0:
            raise NetlistError("capacitor %s requires positive capacitance" % tokens[0])
        model = tokens[4].casefold()
        if model != "pipcap":
            raise NetlistError("unsupported capacitor model %s at line %d" % (tokens[4], record.line_number))
        params = _parameter_map(tokens, 5, record)
        _check_multiplicity(tokens[0], params, record)
        return "C", tokens[1:3], 5
    raise NetlistError("unsupported required SPICE element %s at line %d" % (tokens[0], record.line_number))


def _check_multiplicity(name: str, params: dict[str, str], record: Record) -> None:
    if "m" not in params:
        return
    value = _spice_number(params["m"], "%s multiplicity" % name)
    if value <= 0 or not value.is_integer():
        raise ContractRejection("instance %s multiplicity must be a positive integer" % name)


def _reachable_circuits(netlist: Netlist, top: str
                        ) -> tuple[list[Circuit], int, list[Record], list[Record]]:
    root = netlist.circuits.get(top.casefold())
    if root is None:
        raise NetlistError("top subcircuit %s is missing from %s" % (top, netlist.path))
    active: set[str] = set()
    visited: list[Circuit] = []
    device_count = 0
    top_records: list[Record] = []
    reachable_records: list[Record] = []
    seen_record_lines: set[int] = set()

    def visit(circuit: Circuit) -> None:
        nonlocal device_count
        key = circuit.name.casefold()
        if key in active:
            raise NetlistError("recursive subcircuit hierarchy at %s" % circuit.name)
        active.add(key)
        visited.append(circuit)
        for record in circuit.elements:
            kind, _nodes, model_index = _device_info(record, netlist)
            if record.raw_indices[0] not in seen_record_lines:
                reachable_records.append(record)
                seen_record_lines.add(record.raw_indices[0])
            if circuit is root:
                top_records.append(record)
            if kind == "X":
                visit(netlist.circuits[record.text.split()[model_index].casefold()])
            else:
                device_count += 1
        active.remove(key)

    visit(root)
    return visited, device_count, top_records, reachable_records


def _rewrite_record_nodes(record: Record, netlist: Netlist, replacements: dict[str, str],
                          source_line: str) -> str:
    tokens = source_line.split()
    kind, _nodes, model_index = _device_info(record, netlist)
    if kind == "X":
        positions = range(1, model_index)
    elif kind == "M":
        positions = range(1, 5)
    else:
        positions = range(1, 3)
    for index in positions:
        if index >= len(tokens):
            raise NetlistError("cannot normalize a continued KLayout device connection at line %d" %
                               record.line_number)
        tokens[index] = replacements.get(tokens[index].casefold(), tokens[index])
    return " ".join(tokens)


def _layout_comparison_view(netlist: Netlist, top: str, top_records: list[Record], output_dir: Path
                            ) -> tuple[Path, dict[str, str]]:
    circuit = netlist.circuits[top.casefold()]
    header_index = circuit.header.raw_indices[0]
    pin_comments: list[str] = []
    for line in reversed(netlist.lines[:header_index]):
        stripped = line.strip()
        if not stripped:
            continue
        if not stripped.startswith("*"):
            break
        if stripped.casefold().startswith("* pin"):
            fields = stripped.split(maxsplit=2)
            if len(fields) != 3 or fields[1].casefold() != "pin":
                raise NetlistError("malformed KLayout * pin annotation before %s" % top)
            pin_comments.append(fields[2].strip())
    pin_comments.reverse()
    formals = circuit.ports
    if not formals or not all(_NUMERIC_NODE.fullmatch(pin) for pin in formals):
        return netlist.path, {}
    if not pin_comments:
        return netlist.path, {}
    if len(pin_comments) != len(formals):
        raise NetlistError("KLayout top %s has %d * pin annotations for %d formal ports" %
                           (top, len(pin_comments), len(formals)))
    if len(circuit.header.raw_indices) != 1:
        raise NetlistError("KLayout numeric top %s uses a continued .SUBCKT port list" % top)
    if len({pin.casefold() for pin in formals}) != len(formals):
        raise NetlistError("KLayout numeric top %s repeats a formal net ID; port aliases are ambiguous" % top)
    if any(not _IDENTIFIER.fullmatch(label) for label in pin_comments):
        raise NetlistError("KLayout top %s contains a port label unsupported by SPICE normalization" % top)

    used_names: set[str] = {node.casefold() for record in top_records
                            for _kind, nodes, _model_index in [_device_info(record, netlist)]
                            for node in nodes}
    used_names.update(pin.casefold() for pin in formals)
    label_counts: dict[str, int] = {}
    for label in pin_comments:
        label_counts[label.casefold()] = label_counts.get(label.casefold(), 0) + 1

    normalized_ports: list[str] = []
    mapping: dict[str, str] = {}
    for index, (formal, label) in enumerate(zip(formals, pin_comments), start=1):
        candidate = label
        if label_counts[label.casefold()] > 1:
            candidate = "%s__ETRI050_DUP_%d" % (label, index)
        suffix = 1
        base = candidate
        while candidate.casefold() in {name.casefold() for name in normalized_ports}:
            suffix += 1
            candidate = "%s_%d" % (base, suffix)
        normalized_ports.append(candidate)
        mapping[formal] = candidate

    # A port label can already be used by a distinct internal node. Rename that
    # internal node consistently before assigning the label to the formal net.
    mapped_ids = {node.casefold() for node in formals}
    occupied = {name.casefold() for name in used_names}
    occupied.update(name.casefold() for name in normalized_ports)
    internal_renames: dict[str, str] = {}
    port_labels = {name.casefold() for name in normalized_ports}
    for record in top_records:
        _kind, nodes, _model_index = _device_info(record, netlist)
        for node in nodes:
            key = node.casefold()
            if key in mapped_ids or key not in port_labels or key in internal_renames:
                continue
            suffix = 1
            replacement = "__ETRI050_INTERNAL_%d" % suffix
            while replacement.casefold() in occupied:
                suffix += 1
                replacement = "__ETRI050_INTERNAL_%d" % suffix
            internal_renames[key] = replacement
            occupied.add(replacement.casefold())

    replacements = {node.casefold(): name for node, name in mapping.items()}
    replacements.update(internal_renames)
    lines = list(netlist.lines)
    header_tokens = circuit.header.text.split()
    header_tokens[2:] = normalized_ports
    lines[header_index] = " ".join(header_tokens)
    for record in top_records:
        lines[record.raw_indices[0]] = _rewrite_record_nodes(
            record, netlist, replacements, lines[record.raw_indices[0]])
    map_text = "; ".join("%s -> %s" % item for item in mapping.items())
    lines.insert(header_index, "* ETRI050 Netgen port mapping (raw input unchanged): " + map_text)
    output_dir.mkdir(parents=True, exist_ok=True)
    view = output_dir / "layout_netgen.spice"
    view.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return view, mapping

def _device_multiplicity_records(netlist: Netlist, records: list[Record]) -> list[dict]:
    multiplicities = []
    for record in records:
        kind, _nodes, parameter_start = _device_info(record, netlist)
        if kind not in ("M", "D", "R", "C"):
            continue
        tokens = record.text.split()
        params = _parameter_map(tokens, parameter_start, record)
        if "m" not in params:
            continue
        multiplicity = int(_spice_number(params["m"], "%s multiplicity" % tokens[0]))
        if multiplicity <= 1:
            continue
        multiplicities.append({"instance": tokens[0], "model": tokens[parameter_start - 1],
                               "multiplicity": multiplicity, "raw_index": record.raw_indices[0]})
    return multiplicities


def _normalize_device_multiplicity(view: Path, top: str) -> list[dict]:
    netlist = _parse_netlist(view)
    _cells, _count, _top_records, records = _reachable_circuits(netlist, top)
    multiplicities = _device_multiplicity_records(netlist, records)
    if not multiplicities:
        return []

    by_raw_index = {item["raw_index"]: item for item in multiplicities}
    used_names = {record.text.split()[0].casefold()
                  for circuit in netlist.circuits.values() for record in circuit.elements}
    lines = list(netlist.lines)
    for record in records:
        kind, _nodes, parameter_start = _device_info(record, netlist)
        if kind not in ("M", "D", "R", "C"):
            continue
        tokens = record.text.split()
        params = _parameter_map(tokens, parameter_start, record)
        if "m" not in params:
            continue
        multiplicity = int(_spice_number(params["m"], "%s multiplicity" % tokens[0]))
        if multiplicity <= 1:
            continue
        entry = by_raw_index[record.raw_indices[0]]
        base_tokens = [token for token in tokens
                       if not ("=" in token and token.split("=", 1)[0].casefold() == "m")]
        names = [tokens[0]]
        expanded_lines = [" ".join(base_tokens)]
        for copy_index in range(2, multiplicity + 1):
            base_name = "%s__ETRI050_M%d_%d" % (tokens[0], multiplicity, copy_index)
            candidate = base_name
            suffix = 1
            while candidate.casefold() in used_names:
                candidate = "%s_%d" % (base_name, suffix)
                suffix += 1
            used_names.add(candidate.casefold())
            names.append(candidate)
            copy_tokens = list(base_tokens)
            copy_tokens[0] = candidate
            expanded_lines.append(" ".join(copy_tokens))
        lines[record.raw_indices[0]] = "\n".join(expanded_lines)
        for raw_index in record.raw_indices[1:]:
            lines[raw_index] = ""
        entry["expanded_instances"] = names

    provenance = "; ".join(
        "%s %s M=%d -> %s" % (entry["model"], entry["instance"], entry["multiplicity"],
                                ", ".join(entry["expanded_instances"]))
        for entry in multiplicities)
    lines.insert(0, "* ETRI050 Netgen device multiplicity normalization (raw input unchanged): " +
                 provenance)
    view.write_text("\n".join(lines) + "\n", encoding="utf-8")
    for entry in multiplicities:
        del entry["raw_index"]
    return multiplicities


def _resolve_netgen(netgen: str) -> str:
    if os.path.dirname(netgen):
        path = Path(netgen).expanduser()
        if not path.is_file() or not os.access(path, os.X_OK):
            raise OSError("Netgen executable is not executable: %s" % netgen)
        return str(path.resolve())
    resolved = shutil.which(netgen)
    if resolved is None:
        raise OSError("Netgen executable was not found: %s" % netgen)
    return resolved


def _base_result(expected_match: bool, output_dir: Path) -> dict:
    expected = "MATCH" if expected_match else "MISMATCH"
    return {"command": [], "returncode": None, "status": "UNKNOWN",
            "netgen_status": "UNKNOWN", "basis": "input_validation",
            "expected": expected, "passed": False,
            "log": str((output_dir / "netgen.log").resolve()), "errors": []}


def _append_error(result: dict, message: str, log: Path | None = None) -> dict:
    result["errors"].append(message)
    if log is not None:
        try:
            log.parent.mkdir(parents=True, exist_ok=True)
            log.write_text(message + "\n", encoding="utf-8")
            result["log"] = str(log.resolve())
        except OSError:
            pass
    return result

def _output_failure(result: dict, message: str) -> dict:
    result["status"] = "UNKNOWN"
    result["netgen_status"] = "UNKNOWN"
    result["basis"] = "output"
    result["passed"] = False
    result["log"] = None
    result["errors"].append(message)
    return result

def _input_error_basis(message: str) -> str:
    lowered = message.casefold()
    if "maintained netgen setup is missing" in lowered:
        return "netgen_setup"
    if "top subcircuit" in lowered and "is missing" in lowered:
        return "missing_top"
    if lowered.startswith(("unsupported mos model", "unsupported diode model",
                           "unsupported resistor model", "unsupported capacitor model",
                           "unsupported required spice element",
                           "unresolved or unsupported subcircuit")):
        return "unsupported_device"
    return "malformed_input"

def _contract_rejection(result: dict, message: str, log: Path | None = None) -> dict:
    """Represent a domain-invalid device as a proven rejection, not a Netgen run."""
    result["contract_rejection"] = message
    result["status"] = "MISMATCH"
    result["netgen_status"] = "NOT_RUN"
    result["basis"] = "device_contract_rejection"
    result["passed"] = result["expected"] == "MISMATCH"
    if not result["passed"]:
        result["errors"].append("ETRI050 device contract rejected: %s" % message)
    if log is not None:
        try:
            log.parent.mkdir(parents=True, exist_ok=True)
            log.write_text("ETRI050 device contract rejected; Netgen NOT_RUN: %s\n" % message,
                           encoding="utf-8")
        except OSError:
            pass
    return result


def _classify_output(output: str, returncode: int, layout_count: int,
                     reference_count: int) -> tuple[str, str, str]:
    lowered = output.casefold()
    setup_error = ("there were errors reading the setup file" in lowered or
                   re.search(r"error [^\n]*setup", lowered) is not None)
    if setup_error:
        return "UNKNOWN", "UNKNOWN", "netgen_setup"
    input_error = (re.search(r"cannot find cell|error reading netlist|failed to read netlist|invalid netlist",
                             lowered) is not None)
    if input_error:
        return "UNKNOWN", "UNKNOWN", "netgen_input"
    if returncode != 0:
        return "UNKNOWN", "UNKNOWN", "execution"
    expected_match = re.search(r"final result:\s*circuits match uniquely", lowered)
    mismatch = re.search(
        r"final result:\s*(?:circuits do not match|netlists do not match|top level cell failed pin matching|subcell\(s\) failed matching)",
        lowered,
    )
    property_error = ("property errors were found" in lowered or
                      "the following cells had property errors" in lowered)
    if expected_match and not property_error:
        return "MATCH", "MATCH", "netgen"
    if mismatch or property_error:
        return "MISMATCH", "MISMATCH", "netgen"
    not_checked = re.search(
        r"final result:\s*verify:.*?has no elements and/or nodes\.\s*not checked\.", lowered, re.DOTALL
    ) is not None
    if not_checked:
        if (layout_count == 0) != (reference_count == 0):
            return "MISMATCH", "NOT_CHECKED", "empty_vs_nonempty_device_graph"
        return "UNKNOWN", "NOT_CHECKED", "netgen_not_checked"
    return "UNKNOWN", "UNKNOWN", "netgen_no_verdict"


def run_netgen_lvs(layout_spice, layout_top, reference, reference_top, output_dir,
                   netgen="netgen", expected_match=True):
    """Compare ETRI050 SPICE netlists with real Netgen.

    ``expected_match=False`` accepts only a proven Netgen/graph MISMATCH; input,
    setup, parser, and execution errors remain UNKNOWN and always fail. Netgen
    ``NOT_CHECKED`` on two empty graphs remains UNKNOWN; an empty-versus-
    nonempty graph is reported separately as a structural MISMATCH. Comparison
    artifacts are never reused; unrelated files in ``output_dir`` are retained.
    Passive multiplicity expansion maps are returned as provenance, with raw
    inputs left byte-identical.
    """
    out = Path(output_dir).expanduser().resolve()
    result = _base_result(expected_match if isinstance(expected_match, bool) else True, out)
    if not isinstance(expected_match, bool):
        return _append_error(result, "expected_match must be a boolean")
    if not layout_top or not reference_top:
        return _append_error(result, "layout_top and reference_top are required")

    try:
        layout_path = Path(layout_spice).expanduser().resolve()
        reference_path = Path(reference).expanduser().resolve()
        artifacts = [out / "layout_netgen.spice", out / "reference_netgen.spice",
                     out / "netgen_report.txt", out / "netgen.log"]
        inputs = {layout_path, reference_path}
        aliases = [path for path in artifacts if path.resolve() in inputs]
        if aliases:
            names = ", ".join(str(path) for path in aliases)
            return _output_failure(
                result, "comparison artifact path aliases a raw input; refusing to write: %s" % names)
        existing = [path for path in artifacts if path.exists()]
        if existing:
            names = ", ".join(str(path) for path in existing)
            return _output_failure(
                result, "comparison output artifacts already exist; refusing reuse: %s" % names)
        out.mkdir(parents=True, exist_ok=True)
    except (OSError, RuntimeError) as exc:
        return _output_failure(result, "cannot prepare output paths: %s" % exc)

    log_path = out / "netgen.log"
    report_path = out / "netgen_report.txt"
    reference_copy = out / "reference_netgen.spice"
    try:
        if not SETUP.is_file():
            raise NetlistError("maintained Netgen setup is missing: %s" % SETUP)
        layout_netlist = _parse_netlist(layout_path)
        reference_netlist = _parse_netlist(reference_path)
        _layout_cells, layout_count, layout_records, layout_all_records = _reachable_circuits(
            layout_netlist, layout_top)
        _reference_cells, reference_count, _reference_records, reference_all_records = (
            _reachable_circuits(reference_netlist, reference_top))
        layout_needs_multiplicity_view = bool(
            _device_multiplicity_records(layout_netlist, layout_all_records))
        reference_needs_multiplicity_view = bool(
            _device_multiplicity_records(reference_netlist, reference_all_records))
    except ContractRejection as exc:
        return _contract_rejection(result, str(exc), log_path)
    except NetlistError as exc:
        result["basis"] = _input_error_basis(str(exc))
        return _append_error(result, str(exc), log_path)
    except OSError as exc:
        result["basis"] = "output"
        return _append_error(result, str(exc), log_path)

    try:
        executable = _resolve_netgen(str(netgen))
    except OSError as exc:
        result["basis"] = "execution"
        return _append_error(result, str(exc), log_path)
    try:
        layout_view, pin_mapping = _layout_comparison_view(
            layout_netlist, layout_top, layout_records, out)
        layout_multiplicity_normalization = []
        if layout_needs_multiplicity_view:
            layout_copy = out / "layout_netgen.spice"
            if layout_view.resolve() == layout_path:
                shutil.copyfile(layout_path, layout_copy)
                layout_view = layout_copy
            layout_multiplicity_normalization = _normalize_device_multiplicity(
                layout_view, layout_top)

        reference_view = reference_path
        reference_multiplicity_normalization = []
        if reference_needs_multiplicity_view:
            shutil.copyfile(reference_path, reference_copy)
            reference_view = reference_copy
            reference_multiplicity_normalization = _normalize_device_multiplicity(
                reference_view, reference_top)
        elif layout_path == reference_path and layout_view.resolve() == layout_path:
            shutil.copyfile(reference_path, reference_copy)
            reference_view = reference_copy
    except NetlistError as exc:
        result["basis"] = _input_error_basis(str(exc))
        return _append_error(result, str(exc), log_path)
    except OSError as exc:
        result["basis"] = "output"
        return _append_error(result, str(exc), log_path)

    result["layout_view"] = str(layout_view.resolve())
    result["reference_view"] = str(reference_view.resolve())
    result["layout_pin_mapping"] = pin_mapping
    result["layout_multiplicity_normalization"] = layout_multiplicity_normalization
    result["reference_multiplicity_normalization"] = reference_multiplicity_normalization
    command = [executable, "-batch", "lvs",
               "%s %s" % (layout_view.resolve(), layout_top),
               "%s %s" % (reference_view.resolve(), reference_top),
               str(SETUP.resolve()), str(report_path.resolve())]
    result["command"] = command
    try:
        completed = subprocess.run(command, cwd=str(out), stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                   errors="replace", check=False)
    except OSError as exc:
        result["basis"] = "execution"
        return _append_error(result, str(exc), log_path)
    result["returncode"] = completed.returncode
    output = completed.stdout or ""
    try:
        if report_path.exists():
            report = report_path.read_text(encoding="utf-8", errors="replace")
            output = output + "\n--- Netgen comparison report ---\n" + report
    except OSError as exc:
        output += "\nCould not read Netgen comparison report: %s\n" % exc
    try:
        log_path.write_text(output, encoding="utf-8")
    except OSError as exc:
        result["errors"].append("cannot write Netgen log: %s" % exc)
    result["log"] = str(log_path.resolve())
    status, netgen_status, basis = _classify_output(
        output, completed.returncode, layout_count, reference_count)
    result.update(status=status, netgen_status=netgen_status, basis=basis)
    expected = "MATCH" if expected_match else "MISMATCH"
    result["expected"] = expected
    if status != expected:
        result["errors"].append("LVS comparison status %s, expected %s" % (status, expected))
    if "No property " in output and re.search(
            r"No property (?:w|l|m|c|value) found for device (?:nmos4|pmos4|pdiode|ndiode|p2res|p2hres|pipcap)",
            output, re.IGNORECASE):
        result["status"] = "UNKNOWN"
        result["netgen_status"] = "UNKNOWN"
        result["basis"] = "netgen_setup"
        result["errors"].append("Netgen did not expose a required ETRI050 comparison property")
    result["passed"] = result["status"] == expected and not result["errors"]
    return result


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run ETRI050 Netgen LVS on SPICE subcircuits.")
    parser.add_argument("--layout", required=True, help="layout/extracted SPICE netlist")
    parser.add_argument("--layout-top", required=True, help="layout subcircuit to compare")
    parser.add_argument("--schematic", required=True, help="reference/schematic SPICE netlist")
    parser.add_argument("--schematic-top", required=True, help="reference subcircuit to compare")
    parser.add_argument("--output-dir", required=True, help="directory for Netgen logs and normalized view")
    parser.add_argument("--netgen", default="netgen", help="Netgen 1.5.316 executable (default: netgen)")
    parser.add_argument("--expect-lvs", choices=("match", "mismatch"), default="match",
                        help="expected proven comparison result (default: match)")
    args = parser.parse_args(argv)
    result = run_netgen_lvs(args.layout, args.layout_top, args.schematic,
                            args.schematic_top, args.output_dir, args.netgen,
                            args.expect_lvs == "match")
    print("LVS comparison: %s (expected %s; Netgen %s)" %
          (result["status"], result["expected"], result["netgen_status"]))
    print("Netgen log: %s" % result["log"])
    if result.get("layout_pin_mapping"):
        print("Layout port mapping: %s" % result["layout_pin_mapping"])
    for side in ("layout", "reference"):
        multiplicity = result.get(side + "_multiplicity_normalization", [])
        if multiplicity:
            print("%s device multiplicity normalization: %s" %
                  (side.capitalize(), multiplicity))
    for error in result["errors"]:
        print("ERROR: %s" % error, file=sys.stderr)
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
