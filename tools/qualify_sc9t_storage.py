#!/usr/bin/env python3
"""Run retained, candidate-bound electrical diagnostics for the 9T storage cells.

This is a research qualification runner, not vendor signoff or a timing library.
It accepts only an ordinary generated library and writes a fresh evidence tree.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess

import verify_magic_extraction
import verify_sc_9t

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = "ETRI050_gen_sc_9t"
STORAGE_CELLS = ("DFFPOSX1", "DFFNEGX1", "DFFSRX1",
                 "LATCHX1", "LATCHNAND1", "LATCHSRX1")
STORAGE_PORTS = {
    "DFFPOSX1": {"D", "CLK", "Q", "VDD", "VSS"},
    "DFFNEGX1": {"D", "CLK", "Q", "VDD", "VSS"},
    "DFFSRX1": {"D", "CLK", "S", "R", "Q", "VDD", "VSS"},
    "LATCHX1": {"D", "EN", "ENB", "Q", "VDD", "VSS"},
    "LATCHNAND1": {"D", "EN", "Q", "VDD", "VSS"},
    "LATCHSRX1": {"D", "EN", "SB", "RB", "Q", "VDD", "VSS"}}
CORNER_NAMES = ("TT", "SS", "FF", "SF", "FS")
DEFAULT_NUMERICAL = STORAGE_CELLS
DEFAULT_SENSITIVITY = ("DFFPOSX1", "DFFNEGX1", "DFFSRX1")
LOADS_F = (20e-15, 100e-15)
SLEWS_NS = (0.1, 1.0, 10.0)
MAX_STEPS_S = (200e-12, 50e-12)
METHODS = ("trap", "gear2")
RETENTION_S = 20e-6
_SPICE_ENV = {**os.environ, "OMP_NUM_THREADS": "1"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def save_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def run_process(command, cwd: Path, log_path: Path, *, spice=False):
    env = _SPICE_ENV if spice else None
    completed = subprocess.run(list(map(str, command)), cwd=cwd, env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, encoding="utf-8", errors="replace",
                               check=False)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(completed.stdout, encoding="utf-8")
    return {"command": list(map(str, command)), "returncode": completed.returncode,
            "log": str(log_path.resolve()), "output": completed.stdout}


def _subckt_text(netlist: Path, cell: str):
    text = netlist.read_text(encoding="utf-8", errors="replace")
    match = re.search(r"^\.subckt\s+" + re.escape(cell) + r"\s+([^\n]*)\n(.*?)^\.ends(?:\s+\S+)?\s*$",
                      text, re.I | re.M | re.S)
    if not match:
        raise ValueError("candidate netlist lacks .subckt " + cell)
    return match.group(1).split(), match.group(2)


def topology(netlist: Path, cell: str):
    ports, body = _subckt_text(netlist, cell)
    nodes, mos, resistors, capacitors = set(), [], 0, 0
    logical = []
    for line in body.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith(("*", ".")):
            continue
        if stripped.startswith("+") and logical:
            logical[-1] += " " + stripped[1:].strip()
        else:
            logical.append(stripped)
    for line in logical:
        fields = line.split()
        kind = fields[0][0].upper()
        if kind == "M" and len(fields) >= 6:
            drain, gate, source, bulk = fields[1:5]
            nodes.update((drain, gate, source, bulk))
            mos.append({"name": fields[0], "drain": drain, "gate": gate,
                        "source": source, "bulk": bulk})
        elif kind in {"R", "C"} and len(fields) >= 4:
            nodes.update(fields[1:3])
            if kind == "R":
                resistors += 1
            else:
                capacitors += 1
    nodes.update(port for port in ports if port != "0")
    nodes.discard("0")
    all_nodes = sorted(nodes, key=str.casefold)
    public_nodes = {port.casefold() for port in ports if port != "0"}
    internal_nodes = [node for node in all_nodes if node.casefold() not in public_nodes]
    node_indices = {node: index for index, node in enumerate(all_nodes)}
    return {"ports": ports, "nodes": all_nodes, "internal_nodes": internal_nodes,
            "node_indices": node_indices, "mos": mos, "mos_count": len(mos),
            "resistor_count": resistors, "capacitor_count": capacitors}


def _ordinary_mos_count_check(cell: str, observed):
    """Enforce the declared 18-MOS ordinary DFF contract; other cells use LVS."""
    expected = 18 if cell in ("DFFPOSX1", "DFFNEGX1") else None
    return {"applies": expected is not None, "expected_mos_count": expected,
            "observed_mos_count": observed,
            "passed": expected is None or observed == expected}


def extract_all_net_rc(gds: Path, cell: str, out: Path):
    """Use selected-top extresist-all extraction; prove all cell nets were emitted."""
    out.mkdir(parents=True, exist_ok=False)
    magic = shutil.which("magic")
    tech = ROOT / "libs.tech/magic/SCN3ME_SUBM.10.ETRI.tech"
    if not magic or not tech.is_file():
        return {"status": "UNAVAILABLE", "passed": False,
                "reason": "Magic executable or canonical ETRI050 technology is unavailable",
                "magic": magic, "technology": str(tech)}
    tcl = out / "extract_rc.tcl"
    commands = [
        "tech load %s -noprompt" % verify_magic_extraction._magic_quote(tech.resolve()),
        'cif istyle "lambda=0.10(ETRI)"',
        "gds flatglob none", "gds flatten no",
        "gds read %s" % verify_magic_extraction._magic_quote(gds.resolve()),
        "::magic::load %s" % verify_magic_extraction._magic_quote(cell),
        "select top cell", "expand", "extract all",
        "extract do resistance", "extract do capacitance", "extract do coupling",
        "ext2sim labels on", "ext2sim", "extresist threshold 0",
        "extresist tolerance 0.001", "extresist simplify off",
        "extresist extout on", "extresist all", "ext2spice lvs",
        "ext2spice cthresh 0", "ext2spice rthresh 0",
        "ext2spice extresist on", "ext2spice", "quit -noprompt", ""]
    tcl.write_text("\n".join(commands), encoding="utf-8")
    completed = subprocess.run([magic, "-dnull", "-noconsole"], cwd=out,
                               env=_SPICE_ENV, input=tcl.read_text(),
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, encoding="utf-8", errors="replace",
                               check=False)
    log_path = out / "magic.log"
    log_path.write_text(completed.stdout, encoding="utf-8")
    run = {"command": [magic, "-dnull", "-noconsole", "<", str(tcl.resolve())],
           "returncode": completed.returncode, "log": str(log_path.resolve()),
           "output": completed.stdout}
    pex = out / (cell + ".spice")
    if not pex.is_file():
        matches = list(out.glob("*.spice"))
        if len(matches) == 1:
            pex = matches[0]
    counts = {}
    for field in ("total", "extracted", "output"):
        label = {"total": "Total Nets", "extracted": "Nets extracted",
                 "output": "Nets output"}[field]
        found = re.findall(r"(?im)^\s*" + re.escape(label) + r"\s*:\s*(\d+)",
                           completed.stdout)
        counts[field] = int(found[-1]) if found else None
    summary = {"status": "FAIL", "passed": False, "cell": cell,
               "gds": str(gds.resolve()), "gds_sha256": sha256(gds),
               "magic": run, "net_counts": counts,
               "selection_recipe": "select top cell; expand; extresist all",
               "netlist": str(pex.resolve()) if pex.is_file() else None}
    warnings = [line.strip() for line in completed.stdout.splitlines()
                if re.search(r"warning|contact size", line, re.I)]
    summary["warnings"] = warnings
    if pex.is_file():
        summary["netlist_sha256"] = sha256(pex)
        try:
            graph = topology(pex, cell)
            summary["topology"] = {key: graph[key] for key in
                                   ("mos_count", "resistor_count", "capacitor_count",
                                    "ports", "nodes")}
        except Exception as error:
            summary["topology_error"] = "%s: %s" % (type(error).__name__, error)
            graph = None
    else:
        graph = None
    complete = (counts["total"] is not None and counts["total"] > 0
                and counts["extracted"] == counts["total"]
                and counts["output"] == counts["total"])
    count_check = _ordinary_mos_count_check(
        cell, graph["mos_count"] if graph is not None else None)
    summary["ordinary_mos_count"] = count_check
    pex_ok = (completed.returncode == 0 and pex.is_file() and graph is not None
              and graph["mos_count"] > 0 and graph["resistor_count"] > 0
              and graph["capacitor_count"] > 0 and count_check["passed"])
    summary["all_net_rc_complete"] = complete
    summary["passed"] = complete and pex_ok
    if not count_check["passed"]:
        summary["failure"] = "%s contains %s MOS devices; expected 18" % (
            cell, count_check["observed_mos_count"])
    summary["status"] = "PASS" if summary["passed"] else "FAIL"
    save_json(out / "summary.json", summary)
    return summary


def spice_number(value):
    return "%.17g" % float(value)


def _waveform(initial_level: int, transitions, stop_ns: float,
              slew_ns: float, supply_v: float):
    level = int(initial_level)
    points = [(0.0, supply_v if level else 0.0)]
    for start_ns, new_level in transitions:
        new_level = int(new_level)
        if new_level == level:
            continue
        if start_ns <= points[-1][0]:
            raise ValueError("stimulus transitions overlap or are not strictly increasing")
        points.extend(((start_ns, supply_v if level else 0.0),
                       (start_ns + slew_ns, supply_v if new_level else 0.0)))
        level = new_level
    if stop_ns <= points[-1][0]:
        raise ValueError("stimulus stop must follow its last transition")
    points.append((stop_ns, supply_v if level else 0.0))
    return points


def _dff_protocol(cell: str, supply_v: float, slew_ns: float):
    """Return two-bit capture/retention and public-control protocols for storage cells."""
    if cell not in STORAGE_CELLS:
        raise ValueError("unsupported storage cell: " + cell)

    first_capture = 10.0
    inactive_edge = 80.0
    second_capture = 21_300.0
    hold_1 = second_capture - 100.0
    hold_0 = second_capture + slew_ns + 21_000.0 + 100.0
    stop = hold_0 + 1_000.0
    capture_1 = first_capture + slew_ns + 20.0
    capture_0 = second_capture + slew_ns + 20.0
    # Observe the written state before disabling a latch, not on its closing edge.
    first_latch_close = capture_1 + 20.0
    waveforms, samples = {}, []

    def add_sample(time_ns, expected, label):
        samples.append((time_ns, expected, label))

    if cell in ("DFFPOSX1", "DFFNEGX1"):
        negative = cell == "DFFNEGX1"
        idle, active = (1, 0) if negative else (0, 1)
        waveforms = {
            "D": _waveform(1, [(45.0, 0),
                               (second_capture + slew_ns + 150.0, 1)],
                           stop, slew_ns, supply_v),
            "CLK": _waveform(idle, [(first_capture, active),
                                    (inactive_edge, idle),
                                    (second_capture, active)],
                             stop, slew_ns, supply_v)}
        add_sample(capture_1, 1, "capture_bit_1")
        add_sample(inactive_edge + slew_ns + 20.0, 1, "inactive_edge_hold_bit_1")
        add_sample(hold_1, 1, "hold_20us_bit_1")
        add_sample(capture_0, 0, "capture_bit_0")
        add_sample(second_capture + slew_ns + 100.0, 0, "active_phase_hold_bit_0")
        add_sample(hold_0, 0, "hold_20us_bit_0")
    elif cell == "DFFSRX1":
        reset_assert = second_capture + slew_ns + 60.0
        reset_release = reset_assert + 50.0
        second_data_change = reset_release + slew_ns + 50.0
        waveforms = {
            "D": _waveform(1, [(45.0, 0), (second_data_change, 1)],
                           stop, slew_ns, supply_v),
            "CLK": _waveform(0, [(first_capture, 1), (inactive_edge, 0),
                                 (second_capture, 1)],
                             stop, slew_ns, supply_v),
            "S": _waveform(1, [(40.0, 0), (70.0, 1)],
                           stop, slew_ns, supply_v),
            "R": _waveform(1, [(reset_assert, 0), (reset_release, 1)],
                           stop, slew_ns, supply_v)}
        add_sample(capture_1, 1, "capture_bit_1")
        add_sample(inactive_edge + slew_ns + 20.0, 1, "inactive_edge_hold_bit_1")
        add_sample(40.0 + slew_ns + 20.0, 1, "set_assert_bit_1")
        add_sample(100.0 + slew_ns + 20.0, 1, "set_release_hold_bit_1")
        add_sample(hold_1, 1, "hold_20us_bit_1")
        add_sample(capture_0, 0, "capture_bit_0")
        add_sample(reset_assert + slew_ns + 20.0, 0, "reset_assert_bit_0")
        add_sample(reset_release + slew_ns + 20.0, 0, "reset_release_hold_bit_0")
        add_sample(hold_0, 0, "hold_20us_bit_0")
    elif cell == "LATCHX1":
        first_data_change = first_latch_close + slew_ns + 20.0
        first_0_hold = first_data_change + slew_ns + 20.0
        first_enb_assert = first_0_hold + 20.0
        first_1_hold = first_enb_assert + slew_ns + 20.0
        first_enable_assert = first_1_hold + 20.0
        first_2_hold = first_enable_assert + slew_ns + 20.0
        close_0 = second_capture + slew_ns + 50.0
        close_1 = second_capture + 2.0 * slew_ns + 100.0
        close_2 = second_capture + 3.0 * slew_ns + 150.0
        second_data_change = second_capture + 4.0 * slew_ns + 200.0
        waveforms = {
            "D": _waveform(1, [(first_data_change, 0), (second_data_change, 1)],
                           stop, slew_ns, supply_v),
            "EN": _waveform(0, [(first_capture, 1), (first_latch_close, 0),
                                (first_enable_assert, 1), (second_capture, 1),
                                (close_0, 0), (close_2, 1)],
                            stop, slew_ns, supply_v),
            "ENB": _waveform(0, [(first_enb_assert, 1), (second_capture, 0),
                                 (close_1, 1)],
                             stop, slew_ns, supply_v)}
        add_sample(capture_1, 1, "capture_bit_1")
        add_sample(first_0_hold, 1, "hold_1_EN0_ENB0")
        add_sample(first_1_hold, 1, "hold_1_EN0_ENB1")
        add_sample(first_2_hold, 1, "hold_1_EN1_ENB1")
        add_sample(hold_1, 1, "hold_20us_bit_1")
        add_sample(capture_0, 0, "capture_bit_0")
        add_sample(close_0 + slew_ns + 20.0, 0, "hold_0_EN0_ENB0")
        add_sample(close_1 + slew_ns + 20.0, 0, "hold_0_EN0_ENB1")
        add_sample(close_2 + slew_ns + 20.0, 0, "hold_0_EN1_ENB1")
        add_sample(hold_0, 0, "hold_20us_bit_0")
    elif cell == "LATCHNAND1":
        first_data_change = first_latch_close + slew_ns + 20.0
        close_0 = second_capture + slew_ns + 50.0
        second_data_change = close_0 + slew_ns + 50.0
        waveforms = {
            "D": _waveform(1, [(first_data_change, 0), (second_data_change, 1)],
                           stop, slew_ns, supply_v),
            "EN": _waveform(0, [(first_capture, 1), (first_latch_close, 0),
                                (second_capture, 1), (close_0, 0)],
                            stop, slew_ns, supply_v)}
        add_sample(capture_1, 1, "capture_bit_1")
        add_sample(first_data_change + slew_ns + 20.0, 1, "hold_1_EN0")
        add_sample(hold_1, 1, "hold_20us_bit_1")
        add_sample(capture_0, 0, "capture_bit_0")
        add_sample(close_0 + slew_ns + 20.0, 0, "hold_0_EN0")
        add_sample(hold_0, 0, "hold_20us_bit_0")
    else:
        set_assert = first_latch_close + slew_ns + 20.0
        set_release = set_assert + 50.0
        reset_assert = second_capture + slew_ns + 100.0
        reset_release = reset_assert + 50.0
        second_enable_close = second_capture + slew_ns + 50.0
        second_data_change = reset_release + slew_ns + 50.0
        both_assert = 180.0
        r_first_release = 230.0
        r_then_s_release = 300.0
        s_first_assert = 400.0
        s_first_release = 450.0
        s_then_r_release = 520.0
        simultaneous_assert = 600.0
        simultaneous_release = 650.0
        waveforms = {
            "D": _waveform(1, [(100.0, 0), (380.0, 1),
                               (580.0, 0), (second_data_change, 1)],
                           stop, slew_ns, supply_v),
            "EN": _waveform(0, [(first_capture, 1), (first_latch_close, 0),
                                (second_capture, 1), (second_enable_close, 0)],
                            stop, slew_ns, supply_v),
            "SB": _waveform(1, [(set_assert, 0), (set_release, 1),
                                (both_assert, 0), (r_then_s_release, 1),
                                (s_first_assert, 0), (s_first_release, 1),
                                (simultaneous_assert, 0),
                                (simultaneous_release, 1)],
                            stop, slew_ns, supply_v),
            "RB": _waveform(1, [(both_assert, 0), (r_first_release, 1),
                                (s_first_assert, 0), (s_then_r_release, 1),
                                (simultaneous_assert, 0),
                                (simultaneous_release, 1),
                                (reset_assert, 0), (reset_release, 1)],
                            stop, slew_ns, supply_v)}
        add_sample(capture_1, 1, "capture_bit_1")
        add_sample(set_assert + slew_ns + 20.0, 1, "set_assert_bit_1")
        add_sample(set_release + slew_ns + 20.0, 1, "set_release_hold_bit_1")
        add_sample(both_assert + slew_ns + 20.0, 1, "both_asserted_set_priority")
        add_sample(r_first_release + slew_ns + 20.0, 1, "both_release_R_first")
        add_sample(r_then_s_release + slew_ns + 20.0, 1, "both_release_R_then_S")
        add_sample(s_first_assert + slew_ns + 20.0, 1,
                   "both_release_S_first_priority")
        add_sample(s_first_release + slew_ns + 20.0, 0, "both_release_S_first")
        add_sample(s_then_r_release + slew_ns + 20.0, 0, "both_release_S_then_R")
        add_sample(simultaneous_assert + slew_ns + 20.0, 1,
                   "simultaneous_release_set_priority")
        add_sample(simultaneous_release + slew_ns + 20.0, 1,
                   "simultaneous_release_hold_bit_1")
        add_sample(hold_1, 1, "hold_20us_bit_1")
        add_sample(capture_0, 0, "capture_bit_0")
        add_sample(reset_assert + slew_ns + 20.0, 0, "reset_assert_bit_0")
        add_sample(reset_release + slew_ns + 20.0, 0, "reset_release_hold_bit_0")
        add_sample(hold_0, 0, "hold_20us_bit_0")

    return waveforms, samples, stop


def _topology_measure_commands(graph, instance_index):
    """Reduce accepted-point voltages without adding circuit elements."""
    rows = []
    prefix = "xdut%d" % instance_index
    public_nodes = {port.casefold() for port in graph["ports"] if port != "0"}
    external_nodes = {port.casefold(): "DUT%d_%s" % (instance_index, port)
                      for port in graph["ports"] if port != "0"}

    def voltage(node):
        if node == "0":
            return "0 * time"
        scoped = external_nodes.get(node.casefold(), "%s.%s" % (prefix, node))
        return "v(%s)" % scoped

    def extrema(name, vector):
        for bound, function in (("min", "vecmin"), ("max", "vecmax")):
            result = "%s_%s_%d" % (name, bound, instance_index)
            rows.extend(["let %s = %s(%s)" % (result, function, vector),
                         "print %s" % result])

    for index, node in enumerate(graph["nodes"]):
        if node.casefold() not in public_nodes:
            extrema("n%d" % index, voltage(node))
    axes = (("vgs", "gate", "source"), ("vgd", "gate", "drain"),
            ("vds", "drain", "source"), ("vbs", "bulk", "source"))
    for index, mos in enumerate(graph["mos"]):
        for label, positive, negative in axes:
            rows.append("let __sc9t_bias = (%s) - (%s)" %
                        (voltage(mos[positive]), voltage(mos[negative])))
            extrema("m%d_%s" % (index, label), "__sc9t_bias")
    return rows


def _resolved_pwl_points(points, waveform_stop_ns):
    """Resolve edge neighborhoods without changing the physical PWL function."""
    if len(points) < 2:
        return points
    resolved = dict(points)
    for index, ((left, left_value), (right, right_value)) in enumerate(
            zip(points, points[1:])):
        if left_value == right_value:
            continue
        duration = right - left
        for subdivision in range(1, 16):
            time = left + duration * subdivision / 16.0
            resolved[time] = left_value + (right_value - left_value) * (
                (time - left) / duration)
        next_time, next_value = (
            points[index + 2] if index + 2 < len(points)
            else (waveform_stop_ns, right_value))
        if next_value != right_value:
            continue
        limit = min(next_time, waveform_stop_ns)
        # Internal switching can lag the input ramp. Keep geometric local
        # breakpoints within the protocol's 20 ns settled-observation margin.
        offset = duration / 100.0
        while offset < 20.0:
            time = right + offset
            if time >= limit:
                break
            if time > right:
                resolved[time] = right_value
            offset *= 2.0
    return sorted(resolved.items())


def _instance_definition(cell, graph, waveforms, supply_v, load_f, index):
    ports = graph["ports"]
    prefix = "DUT%d" % index
    external = {pin: "%s_%s" % (prefix, pin) for pin in ports}
    q_node = external["Q"]
    lines = []
    lines.append("VDD_SRC%d %s 0 %s" % (index, external["VDD"], spice_number(supply_v)))
    lines.append("VSS_SENSE%d %s 0 0" % (index, external["VSS"]))
    branches = {"VDD": "i(VDD_SRC%d)" % index,
                "VSS": "i(VSS_SENSE%d)" % index}
    voltage_sources = {"VDD_SRC%d" % index: external["VDD"]}
    for pin in [p for p in ports if p not in ("VDD", "VSS", "Q")]:
        source = "%s_SRC%d" % (pin, index)
        points = waveforms[pin]
        # PWL holds its final value indefinitely. An equal-valued terminal
        # knot adds no stimulus but can force ngspice into a zero-sized step
        # at tstop. Keep the full protocol for coverage/rail checks above.
        if len(points) > 1 and points[-1][1] == points[-2][1]:
            points = points[:-1]
        points = _resolved_pwl_points(points, waveforms[pin][-1][0])
        if len(points) == 1:
            waveform = "DC %s" % spice_number(points[0][1])
        else:
            waveform = "PWL(%s)" % " ".join(
                "%sn %s" % (spice_number(time), spice_number(value))
                for time, value in points)
        lines.append("V%s %s 0 %s" % (source, external[pin], waveform))
        branches[pin] = "i(V%s)" % source
        voltage_sources["V%s" % source] = external[pin]
    lines += ["VQ_SENSE%d %s DUT%d_QLOAD 0" % (index, q_node, index),
              "CLOAD%d DUT%d_QLOAD 0 %s" % (index, index, spice_number(load_f)),
              "X%s %s %s" % (prefix, " ".join(external[pin] for pin in ports), cell)]
    branches["Q"] = "i(VQ_SENSE%d)" % index
    return {"lines": lines, "external": external, "branches": branches,
            "voltage_sources": voltage_sources, "q_vector": "v(%s)" % q_node,
            "input_vectors": {pin: "v(%s)" % external[pin]
                              for pin in waveforms}}


def _interp(a, b, fraction):
    return a + (b - a) * fraction


def _signed_integrals(left, right, dt):
    """Integrate a linearly interpolated signed quantity without sign loss."""
    if left * right >= 0:
        area = .5 * (left + right) * dt
        return max(area, 0.0), max(-area, 0.0)
    split = -left / (right - left)
    first = .5 * left * dt * split
    second = .5 * right * dt * (1.0 - split)
    return max(first, 0.0) + max(second, 0.0), max(-first, 0.0) + max(-second, 0.0)


def _absolute_integral(left, right, dt):
    """Integrate absolute value of a linearly interpolated signed quantity."""
    if left * right >= 0:
        return .5 * (abs(left) + abs(right)) * dt
    split = -left / (right - left)
    return (.5 * abs(left) * dt * split
            + .5 * abs(right) * dt * (1.0 - split))


def _power_interval(left, right, dt):
    positive, negative = _signed_integrals(left, right, dt)
    return (.5 * (left + right) * dt, positive, negative,
            _absolute_integral(left, right, dt))


def _pwl_value(points, time_s):
    times, values = points
    low, high = 0, len(times)
    while low < high:
        middle = (low + high) // 2
        if times[middle] <= time_s:
            low = middle + 1
        else:
            high = middle
    if low == 0:
        return values[0]
    if low >= len(times):
        return values[-1]
    left_time, right_time = times[low - 1], times[low]
    return _interp(values[low - 1], values[low],
                   (time_s - left_time) / (right_time - left_time))


def _empty_power_integral():
    return {"net_j": 0.0, "positive_j": 0.0, "negative_j": 0.0,
            "gross_j": 0.0}


def _add_power_integral(accumulator, left, right, duration):
    net, positive, negative, gross = _power_interval(left, right, duration)
    accumulator["net_j"] += net
    accumulator["positive_j"] += positive
    accumulator["negative_j"] += negative
    accumulator["gross_j"] += gross


def _power_summary(accumulator):
    net = accumulator["net_j"]
    positive = accumulator["positive_j"]
    negative = accumulator["negative_j"]
    gross = accumulator["gross_j"]
    tolerance = max(1e-24, 1e-10 * gross)
    net_residual = net - (positive - negative)
    gross_residual = gross - (positive + negative)
    return {"net_j": net, "gross_j": gross, "positive_j": positive,
            "negative_j": negative, "net_identity_residual_j": net_residual,
            "gross_identity_residual_j": gross_residual,
            "identity_tolerance_j": tolerance,
            "identities_passed": (abs(net_residual) <= tolerance and
                                  abs(gross_residual) <= tolerance)}


def _time_weighted_rms(integral_a_s, square_integral_a2_s, duration_s):
    mean = integral_a_s / duration_s
    mean_square = square_integral_a2_s / duration_s
    total_rms = math.sqrt(max(0.0, mean_square))
    ac_rms = math.sqrt(max(0.0, mean_square - mean * mean))
    return mean, total_rms, ac_rms


def reduce_trace(trace: Path, instances, sample_expectations, stop_s: float,
                 supply_v: float, output_dir: Path, *, maxstep_s=None,
                 input_waveforms=None, rail_expectations=None,
                 power_comparison_start_s=0.0, retention_windows=None,
                 retention_states=None, coverage_guard_s=0.0):
    """Stream/reduce a full transient and retain its compressed raw evidence."""
    if not math.isfinite(coverage_guard_s) or coverage_guard_s < 0.0:
        raise ValueError("coverage guard must be a finite non-negative duration")
    compressed = output_dir / (trace.name + ".gz")
    input_waveforms = input_waveforms or {}
    rail_expectations = sorted(rail_expectations or [])
    retention_windows = retention_windows or {}
    retention_states = retention_states or {}
    quiet_window = (stop_s - 1e-6, stop_s)
    windows = {**retention_windows, "quiet": quiet_window}
    power_windows = {
        "startup": (0.0, power_comparison_start_s),
        "initialized": (power_comparison_start_s, stop_s),
        **windows}
    metrics = {}
    for instance in instances:
        metrics[instance["name"]] = {
            "samples": {}, "input_rail_samples": {},
            "input_waveforms": {
                pin: {"maximum_absolute_error_v": 0.0, "passed": True}
                for pin in input_waveforms},
            "kcl_peak_a": 0.0, "external_current_peak_a": 0.0,
            "instantaneous_kcl_passed": True,
            "instantaneous_limit_peak_a": 0.0,
            "q_zero_crossings": 0, "source_zero_crossings": 0,
            "power": _empty_power_integral(),
            "window_power": {key: _empty_power_integral()
                             for key in power_windows},
            "window_coverage": {key: 0.0 for key in power_windows},
            "retained_output": {key: {"minimum": math.inf, "maximum": -math.inf}
                                for key in retention_windows},
            "output_load_energy_j": 0.0,
            "output_min_v": math.inf, "output_max_v": -math.inf,
            "quiet": {"duration_s": 0.0, "current_integral_a_s": 0.0,
                      "current_square_integral_a2_s": 0.0,
                      "min_a": math.inf, "max_a": -math.inf,
                      "output_min_v": math.inf, "output_max_v": -math.inf,
                      "zero_crossings": 0}}
    window_charge = {item["name"]: {key: 0.0 for key in windows}
                     for item in instances}
    window_gross = {item["name"]: {key: 0.0 for key in windows}
                    for item in instances}
    all_count, finite = 0, True
    increasing, min_step, max_step = True, math.inf, 0.0
    first_time, last_time = None, None
    whole_kcl_charge = {item["name"]: 0.0 for item in instances}
    whole_gross_charge = {item["name"]: 0.0 for item in instances}
    queries = {}
    rail_queries = {}
    for instance in instances:
        name = instance["name"]
        queries[name] = sorted((time_s, label, expected)
                               for time_s, label, expected in sample_expectations[name])
        rail_queries[name] = rail_expectations
    query_cursor = {item["name"]: 0 for item in instances}
    rail_cursor = {item["name"]: 0 for item in instances}
    previous = None
    previous_trace_time = None
    columns = None
    index_maps = None
    rail_tolerance_v = max(1e-9, supply_v * 1e-6)
    with trace.open("rt", encoding="utf-8", errors="replace") as source, \
            gzip.open(compressed, "wt", encoding="utf-8", compresslevel=2) as saved:
        for line in source:
            saved.write(line)
            if columns is None:
                columns = [item.casefold() for item in line.split()]
                if not columns or columns[0] not in {"time", "time_s"}:
                    raise ValueError("ngspice trace has no time header")
                lookup = {name: index for index, name in enumerate(columns)}
                index_maps = {}
                for instance in instances:
                    item = {"q": lookup[instance["q_vector"].casefold()],
                            "branches": {pin: lookup[vector.casefold()]
                                         for pin, vector in instance["branches"].items()},
                            "sources": {source_name: (
                                lookup["v(" + node.casefold() + ")"],
                                lookup["i(" + source_name.casefold() + ")"])
                                        for source_name, node in instance["voltage_sources"].items()},
                            "inputs": {pin: lookup[vector.casefold()]
                                       for pin, vector in instance["input_vectors"].items()}}
                    index_maps[instance["name"]] = item
                continue
            if not line.strip():
                continue
            values = [float(field) for field in line.split()]
            if len(values) != len(columns):
                raise ValueError("trace row width differs from its header")
            all_count += 1
            row_finite = all(math.isfinite(value) for value in values)
            finite = finite and row_finite
            current_time = values[0]
            if not row_finite:
                increasing = False
                previous = None
                previous_trace_time = None
                continue
            first_time = current_time if first_time is None else first_time
            last_time = current_time
            if previous_trace_time is not None:
                trace_dt = current_time - previous_trace_time
                if not trace_dt > 0.0:
                    increasing = False
                    previous = None
                else:
                    min_step = min(min_step, trace_dt)
                    max_step = max(max_step, trace_dt)
            previous_trace_time = current_time
            metric_time, metric_values = None, None
            if current_time <= stop_s:
                metric_time, metric_values = current_time, values
            elif previous is not None and previous[0] < stop_s:
                span = current_time - previous[0]
                if span > 0.0:
                    fraction = (stop_s - previous[0]) / span
                    metric_time = stop_s
                    metric_values = [_interp(left, right, fraction)
                                     for left, right in zip(previous[1], values)]
            for instance in instances:
                name = instance["name"]
                vectors = index_maps[name]
                for pin, points in input_waveforms.items():
                    actual = values[vectors["inputs"][pin]]
                    error = abs(actual - _pwl_value(points, current_time))
                    measurement = metrics[name]["input_waveforms"][pin]
                    measurement["maximum_absolute_error_v"] = max(
                        measurement["maximum_absolute_error_v"], error)
                    measurement["passed"] = (measurement["passed"] and
                                             error <= rail_tolerance_v)
            if previous is not None and metric_time is not None:
                dt = metric_time - previous[0]
                if not dt > 0.0:
                    increasing = False
                else:
                    for instance in instances:
                        name = instance["name"]
                        vectors = index_maps[name]
                        left_values, right_values = previous[1], metric_values
                        left_branches = {pin: left_values[idx]
                                         for pin, idx in vectors["branches"].items()}
                        right_branches = {pin: right_values[idx]
                                          for pin, idx in vectors["branches"].items()}
                        left_kcl = sum(left_branches.values())
                        right_kcl = sum(right_branches.values())
                        left_gross = sum(abs(value) for value in left_branches.values())
                        right_gross = sum(abs(value) for value in right_branches.values())
                        left_limit, right_limit = (max(1e-9, .02 * left_gross),
                                                   max(1e-9, .02 * right_gross))
                        whole_kcl_charge[name] += .5 * (left_kcl + right_kcl) * dt
                        whole_gross_charge[name] += sum(
                            sum(_signed_integrals(left_branches[pin],
                                                  right_branches[pin], dt))
                            for pin in left_branches)
                        peak = max(abs(left_kcl), abs(right_kcl))
                        metrics[name]["kcl_peak_a"] = max(
                            metrics[name]["kcl_peak_a"], peak)
                        metrics[name]["external_current_peak_a"] = max(
                            metrics[name]["external_current_peak_a"],
                            left_gross, right_gross)
                        metrics[name]["instantaneous_limit_peak_a"] = max(
                            metrics[name]["instantaneous_limit_peak_a"],
                            left_limit, right_limit)
                        metrics[name]["instantaneous_kcl_passed"] = (
                            metrics[name]["instantaneous_kcl_passed"] and
                            abs(left_kcl) <= left_limit and
                            abs(right_kcl) <= right_limit)
                        left_q = left_values[vectors["q"]]
                        right_q = right_values[vectors["q"]]
                        if left_q == 0 or left_q * right_q < 0:
                            metrics[name]["q_zero_crossings"] += 1
                        metrics[name]["output_min_v"] = min(
                            metrics[name]["output_min_v"], left_q, right_q)
                        metrics[name]["output_max_v"] = max(
                            metrics[name]["output_max_v"], left_q, right_q)
                        left_supply, right_supply = (
                            -left_branches["VDD"], -right_branches["VDD"])
                        if left_supply == 0 or left_supply * right_supply < 0:
                            metrics[name]["source_zero_crossings"] += 1
                        left_power = -sum(
                            left_values[voltage_idx] * left_values[current_idx]
                            for voltage_idx, current_idx in vectors["sources"].values())
                        right_power = -sum(
                            right_values[voltage_idx] * right_values[current_idx]
                            for voltage_idx, current_idx in vectors["sources"].values())
                        _add_power_integral(metrics[name]["power"],
                                            left_power, right_power, dt)
                        q_index = vectors["q"]
                        left_load_power = left_values[q_index] * left_branches["Q"]
                        right_load_power = right_values[q_index] * right_branches["Q"]
                        metrics[name]["output_load_energy_j"] += .5 * (
                            left_load_power + right_load_power) * dt
                        for window_name, (start, end) in windows.items():
                            lo, hi = max(previous[0], start), min(current_time, end)
                            if hi <= lo:
                                continue
                            alpha, beta = ((lo - previous[0]) / dt,
                                           (hi - previous[0]) / dt)
                            kl = _interp(left_kcl, right_kcl, alpha)
                            kr = _interp(left_kcl, right_kcl, beta)
                            span = hi - lo
                            window_charge[name][window_name] += .5 * (kl + kr) * span
                            window_gross[name][window_name] += sum(
                                sum(_signed_integrals(
                                    _interp(left_branches[pin], right_branches[pin], alpha),
                                    _interp(left_branches[pin], right_branches[pin], beta),
                                    span))
                                for pin in left_branches)
                            ql = _interp(left_q, right_q, alpha)
                            qr = _interp(left_q, right_q, beta)
                            if window_name in retention_windows:
                                bounds = metrics[name]["retained_output"][window_name]
                                bounds["minimum"] = min(bounds["minimum"], ql, qr)
                                bounds["maximum"] = max(bounds["maximum"], ql, qr)
                            if window_name == "quiet":
                                il = _interp(left_supply, right_supply, alpha)
                                ir = _interp(left_supply, right_supply, beta)
                                quiet = metrics[name]["quiet"]
                                quiet["duration_s"] += span
                                quiet["current_integral_a_s"] += .5 * (il + ir) * span
                                quiet["current_square_integral_a2_s"] += (
                                    span * (il * il + il * ir + ir * ir) / 3.0)
                                quiet["min_a"] = min(quiet["min_a"], il, ir)
                                quiet["max_a"] = max(quiet["max_a"], il, ir)
                                quiet["output_min_v"] = min(
                                    quiet["output_min_v"], ql, qr)
                                quiet["output_max_v"] = max(
                                    quiet["output_max_v"], ql, qr)
                                if il == 0 or il * ir < 0:
                                    quiet["zero_crossings"] += 1
                        for window_name, (start, end) in power_windows.items():
                            lo, hi = max(previous[0], start), min(current_time, end)
                            if hi <= lo:
                                continue
                            alpha, beta = ((lo - previous[0]) / dt,
                                           (hi - previous[0]) / dt)
                            left = _interp(left_power, right_power, alpha)
                            right = _interp(left_power, right_power, beta)
                            span = hi - lo
                            _add_power_integral(metrics[name]["window_power"][window_name],
                                                left, right, span)
                            metrics[name]["window_coverage"][window_name] += span
                        while query_cursor[name] < len(queries[name]):
                            time_s, label, expected = queries[name][query_cursor[name]]
                            if time_s > current_time:
                                break
                            query_cursor[name] += 1
                            if time_s < previous[0]:
                                metrics[name]["samples"][label] = {
                                    "time_s": time_s, "expected": expected,
                                    "voltage_v": None, "observed": None,
                                    "passed": False,
                                    "failure": "sample time is outside trace coverage"}
                                continue
                            alpha = (time_s - previous[0]) / dt
                            q = _interp(left_q, right_q, alpha)
                            level = (1 if q >= .96 * supply_v else
                                     0 if q <= .04 * supply_v else None)
                            metrics[name]["samples"][label] = {
                                "time_s": time_s, "expected": expected,
                                "voltage_v": q, "observed": level,
                                "passed": level == expected}
                        while rail_cursor[name] < len(rail_queries[name]):
                            time_s, pin, expected, label = rail_queries[name][
                                rail_cursor[name]]
                            if time_s > current_time:
                                break
                            rail_cursor[name] += 1
                            passed = time_s >= previous[0]
                            observed = None
                            if passed:
                                alpha = (time_s - previous[0]) / dt
                                observed = _interp(
                                    left_values[vectors["inputs"][pin]],
                                    right_values[vectors["inputs"][pin]], alpha)
                                passed = abs(observed - expected) <= rail_tolerance_v
                            metrics[name]["input_rail_samples"][label] = {
                                "time_s": time_s, "pin": pin,
                                "expected_v": expected, "observed_v": observed,
                                "passed": passed}
            if metric_time is not None:
                previous = (metric_time, metric_values)
    if all_count == 0 or columns is None:
        raise ValueError("ngspice produced an empty transient trace")

    expected_queries = sum(len(items) for items in sample_expectations.values())
    found_queries = sum(len(item["samples"]) for item in metrics.values())
    expected_rail_checks = len(rail_expectations)
    trace_start_s = first_time
    trace_end_s = last_time
    required_coverage_end_s = stop_s + coverage_guard_s
    coverage_passed = (finite and increasing and first_time is not None and
                       abs(first_time) <= 1e-18 and last_time >= required_coverage_end_s)
    maximum_step_passed = (maxstep_s is not None and max_step > 0.0 and
                           max_step <= maxstep_s)
    results = {}
    for instance in instances:
        name = instance["name"]
        full_limit = max(1e-15, .02 * whole_gross_charge[name])
        periods = {}
        for window_name in retention_windows:
            start, end = windows[window_name]
            duration = end - start
            covered = metrics[name]["window_coverage"][window_name]
            coverage_ok = math.isclose(covered, duration,
                                       rel_tol=1e-9, abs_tol=1e-18)
            duration_ok = (duration >= RETENTION_S or
                           math.isclose(duration, RETENTION_S, rel_tol=0.0, abs_tol=1e-18))
            limit = max(1e-15, .02 * window_gross[name][window_name])
            charge_ok = abs(window_charge[name][window_name]) <= limit
            bounds = metrics[name]["retained_output"][window_name]
            expected_state = retention_states.get(window_name)
            state_ok = (expected_state is None or
                        (math.isfinite(bounds["minimum"]) and
                         math.isfinite(bounds["maximum"]) and
                         (bounds["minimum"] >= .96 * supply_v if expected_state
                          else bounds["maximum"] <= .04 * supply_v)))
            periods[window_name] = {
                "window_s": [start, end], "duration_s": duration,
                "minimum_required_retention_s": RETENTION_S,
                "retention_duration_passed": duration_ok,
                "covered_duration_s": covered, "coverage_passed": coverage_ok,
                "charge_residual_c": window_charge[name][window_name],
                "gross_external_charge_c": window_gross[name][window_name],
                "relative_limit": .02, "absolute_floor_c": 1e-15,
                "output_range_v": bounds,
                "expected_state": expected_state,
                "continuous_state_passed": state_ok if expected_state is not None else None,
                "charge_passed": charge_ok,
                "passed": duration_ok and coverage_ok and charge_ok and state_ok}
        quiet = metrics[name]["quiet"]
        quiet_duration = quiet["duration_s"]
        quiet_coverage = math.isclose(quiet_duration, quiet_window[1] - quiet_window[0],
                                      rel_tol=1e-9, abs_tol=1e-18)
        if quiet_duration > 0:
            mean, total_rms, ac_rms = _time_weighted_rms(
                quiet["current_integral_a_s"],
                quiet["current_square_integral_a2_s"], quiet_duration)
            output_min = quiet["output_min_v"]
            output_max = quiet["output_max_v"]
            quiet_summary = {
                "window_s": [quiet_window[0], quiet_window[1]],
                "duration_s": quiet_duration,
                "coverage_passed": quiet_coverage,
                "time_weighted_mean_a": mean,
                "time_weighted_total_rms_a": total_rms,
                "time_weighted_ac_rms_a": ac_rms,
                "peak_to_peak_a": quiet["max_a"] - quiet["min_a"],
                "output_variation_v": {
                    "minimum": output_min, "maximum": output_max,
                    "peak_to_peak": output_max - output_min},
                "zero_crossings": quiet["zero_crossings"]}
        else:
            quiet_summary = {"status": "UNAVAILABLE_NO_SAMPLES",
                             "coverage_passed": False}
        full_power = _power_summary(metrics[name]["power"])
        power_windows_summary = {}
        for window_name, accumulator in metrics[name]["window_power"].items():
            covered = metrics[name]["window_coverage"][window_name]
            start, end = power_windows[window_name]
            duration = end - start
            summary = _power_summary(accumulator)
            summary.update({"window_s": [start, end],
                            "covered_duration_s": covered,
                            "coverage_passed": math.isclose(
                                covered, duration, rel_tol=1e-9, abs_tol=1e-18)})
            summary["passed"] = (summary["identities_passed"] and
                                 summary["coverage_passed"])
            power_windows_summary[window_name] = summary
        partition = {}
        partition_tolerance = max(1e-24, 1e-10 * full_power["gross_j"])
        for key in ("net_j", "gross_j", "positive_j", "negative_j"):
            partition_sum = sum(power_windows_summary[name][key]
                                for name in ("startup", "initialized"))
            partition[key] = {"whole_window_j": full_power[key],
                              "startup_plus_initialized_j": partition_sum,
                              "residual_j": partition_sum - full_power[key]}
        partition_passed = all(
            abs(value["residual_j"]) <= partition_tolerance
            for value in partition.values())
        power = {
            "sign_convention": "positive means voltage-source power delivered into the DUT ports",
            "full_window": full_power,
            "startup_window": power_windows_summary["startup"],
            "initialized_window": power_windows_summary["initialized"],
            "analysis_windows": {
                key: value for key, value in power_windows_summary.items()
                if key not in ("startup", "initialized")},
            "initialized_comparison_window_s": [
                power_comparison_start_s, stop_s],
            "window_partition": {
                "description": "startup and initialized windows partition the complete 0..stop source-energy integral",
                "components": partition, "tolerance_j": partition_tolerance,
                "passed": partition_passed},
            "passed": (full_power["identities_passed"] and
                       all(item["passed"] for item in power_windows_summary.values()) and
                       partition_passed)}
        samples = metrics[name]["samples"]
        functional = (len(samples) == len(sample_expectations[name]) and
                      all(value["passed"] for value in samples.values()))
        rail_samples = metrics[name]["input_rail_samples"]
        rails_passed = (len(rail_samples) == expected_rail_checks and
                        all(value["passed"] for value in rail_samples.values()))
        waveform_measurements = metrics[name]["input_waveforms"]
        waveforms_passed = bool(waveform_measurements) and all(
            value["passed"] for value in waveform_measurements.values())
        trace_health = (coverage_passed and maximum_step_passed)
        kcl = (trace_health and metrics[name]["instantaneous_kcl_passed"]
               and abs(whole_kcl_charge[name]) <= full_limit
               and all(item["passed"] for item in periods.values()))
        output_min = metrics[name]["output_min_v"]
        output_max = metrics[name]["output_max_v"]
        output_measured = math.isfinite(output_min) and math.isfinite(output_max)
        results[name] = {
            "trace_gzip": str(compressed.resolve()), "sample_count": all_count,
            "all_values_finite": finite, "strictly_increasing_time": increasing,
            "time_coverage_s": [trace_start_s, trace_end_s],
            "full_time_coverage_passed": coverage_passed,
            "configured_maximum_step_s": maxstep_s,
            "actual_maximum_step_s": max_step,
            "maximum_step_passed": maximum_step_passed,
            "minimum_timestep_s": min_step if min_step < math.inf else None,
            "maximum_timestep_s": max_step,
            "input_waveform_measurements": waveform_measurements,
            "input_rail_samples": rail_samples,
            "input_rail_samples_required": expected_rail_checks,
            "input_rails_passed": rails_passed and waveforms_passed,
            "external_port_currents_outward_a": "branch currents from each independent port source; Q uses its 0V sense source",
            "kcl": {"outward_current_sum_peak_abs_a": metrics[name]["kcl_peak_a"],
                    "gross_external_current_peak_a": metrics[name]["external_current_peak_a"],
                    "instantaneous_absolute_floor_a": 1e-9,
                    "instantaneous_relative_limit": .02,
                    "instantaneous_limit_rule": "max(1e-9 A, 0.02 * instantaneous sum(abs(external port currents)))",
                    "instantaneous_limit_peak_a": metrics[name]["instantaneous_limit_peak_a"],
                    "instantaneous_passed": metrics[name]["instantaneous_kcl_passed"],
                    "integrated_residual_c": whole_kcl_charge[name],
                    "gross_external_charge_c": whole_gross_charge[name],
                    "integrated_relative_limit": .02, "integrated_absolute_floor_c": 1e-15,
                    "integrated_limit_c": full_limit,
                    "windows": periods, "passed": kcl},
            "functional": {"samples": samples, "passed": functional},
            "output_range_v": {"minimum": output_min if output_measured else None,
                                "maximum": output_max if output_measured else None,
                                "high_rail_overshoot_v": max(0.0, output_max - supply_v)
                                if output_measured else None,
                                "low_rail_undershoot_v": max(0.0, -output_min)
                                if output_measured else None,
                                "supply_rail_v": supply_v,
                                "zero_crossings": metrics[name]["q_zero_crossings"],
                                "measurement_status": "MEASURED" if output_measured else "UNAVAILABLE_NO_TRACE",
                                "absolute_process_limit": "UNAVAILABLE_NOT_INFERRED"},
            "supply_current_quiet_window": quiet_summary,
            "supply_current_zero_crossings": metrics[name]["source_zero_crossings"],
            "source_power_integrals": power,
            "output_load_energy_j": metrics[name]["output_load_energy_j"],
            "passed": (trace_health and rails_passed and waveforms_passed and
                       kcl and functional and output_measured and
                       quiet_coverage and power["passed"] and
                       all(value["passed"] for value in periods.values()))}
    return {"trace_gzip": str(compressed.resolve()), "rows": all_count,
            "all_values_finite": finite, "strictly_increasing_time": increasing,
            "time_coverage_s": [trace_start_s, trace_end_s],
            "analysis_stop_s": stop_s,
            "coverage_guard_s": coverage_guard_s,
            "required_coverage_end_s": required_coverage_end_s,
            "full_time_coverage_passed": coverage_passed,
            "configured_maximum_step_s": maxstep_s,
            "actual_maximum_step_s": max_step,
            "maximum_step_passed": maximum_step_passed,
            "minimum_timestep_s": min_step if min_step < math.inf else None,
            "maximum_timestep_s": max_step,
            "required_samples": expected_queries,
            "interpolated_samples": found_queries,
            "required_input_rail_samples": expected_rail_checks,
            "instances": results,
            "passed": (coverage_passed and maximum_step_passed and
                       found_queries == expected_queries and
                       all(item["passed"] for item in results.values()))}


def _validate_stimulus_waveforms(waveforms, supply_v, slew_ns, stop_ns,
                                 required_pins):
    if set(waveforms) != set(required_pins):
        raise ValueError("stimulus pins do not match candidate input ports")
    for pin, points in waveforms.items():
        if not points or points[0][0] != 0.0 or points[-1][0] != stop_ns:
            raise ValueError("%s stimulus does not span the complete protocol" % pin)
        previous_time = -math.inf
        for time_ns, value in points:
            if time_ns <= previous_time:
                raise ValueError("%s stimulus has duplicate or unordered timestamps" % pin)
            if value not in (0.0, supply_v):
                raise ValueError("%s stimulus contains a non-rail value" % pin)
            previous_time = time_ns
        for left, right in zip(points, points[1:]):
            if left[1] != right[1] and not math.isclose(
                    right[0] - left[0], slew_ns, rel_tol=1e-10, abs_tol=1e-12):
                raise ValueError("%s stimulus transition does not use the configured slew" % pin)


def run_current_case(netlist: Path, cell: str, graph, supply_v: float,
                     slew_ns: float, maxstep_s: float, method: str,
                     output_dir: Path, model_file: Path, measure_topology: bool):
    output_dir.mkdir(parents=True, exist_ok=False)
    count_check = _ordinary_mos_count_check(cell, graph["mos_count"])
    if not count_check["passed"]:
        return {"status": "FAIL", "passed": False, "cell": cell,
                "method": method, "maxstep_s": maxstep_s,
                "clock_slew_ns": slew_ns, "supply_v": supply_v,
                "temperature_c": 25, "load_f": list(LOADS_F),
                "netlist": str(netlist.resolve()), "netlist_sha256": sha256(netlist),
                "mos_count": graph["mos_count"], "ordinary_18_mos": False,
                "ordinary_mos_count": count_check,
                "failure": "%s contains %s MOS devices; expected 18" %
                           (cell, graph["mos_count"])}
    waveforms, samples_ns, stop_ns = _dff_protocol(cell, supply_v, slew_ns)
    required_pins = {pin for pin in graph["ports"] if pin not in ("Q", "VDD", "VSS")}
    _validate_stimulus_waveforms(waveforms, supply_v, slew_ns, stop_ns,
                                 required_pins)
    input_waveforms = {
        pin: (tuple(time_ns / 1e9 for time_ns, _ in points),
              tuple(value for _, value in points))
        for pin, points in waveforms.items()}
    rail_expectations = [
        (time_ns / 1e9, pin, value, "%s_%02d" % (pin, point_index))
        for pin, points in waveforms.items()
        for point_index, (time_ns, value) in enumerate(points)]
    sample_times = {label: time_ns / 1e9
                    for time_ns, _, label in samples_ns}
    required_samples = ("capture_bit_1", "hold_20us_bit_1",
                        "capture_bit_0", "hold_20us_bit_0")
    if any(label not in sample_times for label in required_samples):
        raise ValueError("storage protocol lacks both-bit initialization and retention samples")
    power_comparison_start_s = sample_times["capture_bit_1"]
    retention_windows = {}
    for index, bit in ((1, 1), (2, 0)):
        end_s = sample_times["hold_20us_bit_%d" % bit]
        latest_change_ns = max(
            right[0] for points in waveforms.values()
            for left, right in zip(points, points[1:])
            if left[1] != right[1] and right[0] / 1e9 < end_s)
        start_ns = latest_change_ns + 20.0
        start_s = start_ns / 1e9
        if end_s - start_s < RETENTION_S:
            raise ValueError("storage retention must last 20 us after the final input/control transition")
        retention_windows["retention_%d" % index] = (start_s, end_s)
        if not any(abs(time_ns - start_ns) < 1e-9 and expected == bit
                   for time_ns, expected, _ in samples_ns):
            label = "retention_start_bit_%d" % bit
            samples_ns.append((start_ns, bit, label))
            sample_times[label] = start_s
    samples_ns.sort(key=lambda sample: sample[0])
    instances, deck = [], ["* %s current, KCL, charge and retention diagnostic" % cell,
                           '.lib "%s" MOS' % model_file.resolve(),
                           '.include "%s"' % netlist.resolve(), ".temp 25"]
    if method == "gear2":
        deck.append(".options method=gear maxord=2")
    sample_expectations = {}
    for index, load_f in enumerate(LOADS_F):
        instance = _instance_definition(cell, graph, waveforms, supply_v,
                                        load_f, index)
        deck.extend(instance["lines"])
        instance["name"] = "load_%gfF" % (load_f * 1e15)
        instance["load_f"] = load_f
        instances.append(instance)
        sample_expectations[instance["name"]] = [
            (time_ns / 1e9, label, expected)
            for time_ns, expected, label in samples_ns]
    stop_s = stop_ns / 1e9
    # Keep ngspice's reported steps strictly below the configured cap despite
    # floating-point rounding; the reducer still checks against maxstep_s.
    tran_hmax_s = maxstep_s * (1.0 - 1e-6)
    tran_stop_s = stop_s + 2.0 * tran_hmax_s
    vectors = []
    for instance in instances:
        vectors.extend([instance["q_vector"], *instance["input_vectors"].values(),
                        *instance["branches"].values()])
        vectors.extend("v(%s)" % node for node in instance["voltage_sources"].values())
    vectors = list(dict.fromkeys(vectors))
    deck.extend([".tran %s %s 0 %s" % (spice_number(tran_hmax_s), spice_number(tran_stop_s),
                                      spice_number(tran_hmax_s)),
                 ".control", "set num_threads=1", "set numdgt=17",
                 "set wr_singlescale", "set wr_vecnames", "run"])
    if measure_topology:
        for index in range(len(instances)):
            deck.extend(_topology_measure_commands(graph, index))
    deck.extend(["wrdata %s %s" % ((output_dir / "currents.dat").resolve(),
                                   " ".join(vectors)), "quit", ".endc", ".end"])
    circuit = output_dir / "current.cir"
    circuit.write_text("\n".join(deck) + "\n")
    run = run_process(["ngspice", "-b", circuit], output_dir,
                      output_dir / "ngspice.log", spice=True)
    if run["returncode"] != 0 or not (output_dir / "currents.dat").is_file():
        return {"status": "FAIL", "passed": False, "cell": cell,
                "supply_v": supply_v, "temperature_c": 25,
                "load_f": list(LOADS_F), "clock_slew_ns": slew_ns,
                "method": method, "maxstep_s": maxstep_s,
                "tran_hmax_s": tran_hmax_s, "tran_stop_s": tran_stop_s,
                "solver_tolerances": "ngspice defaults unchanged",
                "netlist": str(netlist.resolve()), "netlist_sha256": sha256(netlist),
                "mos_count": graph["mos_count"], "ordinary_18_mos": graph["mos_count"] == 18,
                "ordinary_mos_count": count_check,
                "run": run, "deck": str(circuit.resolve()),
                "failure": "ngspice failed or did not produce a transient trace"}
    trace = reduce_trace(
        output_dir / "currents.dat", instances, sample_expectations,
        stop_s, supply_v, output_dir, maxstep_s=maxstep_s,
        input_waveforms=input_waveforms, rail_expectations=rail_expectations,
        power_comparison_start_s=power_comparison_start_s,
        retention_windows=retention_windows,
        retention_states={"retention_1": 1, "retention_2": 0},
        coverage_guard_s=tran_hmax_s)
    measures = {}
    for match in re.finditer(r"(?im)^\s*([a-z][a-z0-9_]*)\s*=\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?)",
                             run["output"]):
        measures[match.group(1).lower()] = float(match.group(2))
    for instance_index, instance in enumerate(instances):
        measured_nodes = []
        for node in graph["internal_nodes"]:
            node_index = graph["node_indices"][node]
            low = measures.get("n%d_min_%d" % (node_index, instance_index))
            high = measures.get("n%d_max_%d" % (node_index, instance_index))
            if low is not None and high is not None:
                measured_nodes.append({"node": node, "minimum_v": low,
                                       "maximum_v": high})
        measured_bias = []
        for mos_index, mos in enumerate(graph["mos"]):
            values = {key: {"minimum_v": measures.get(
                                "m%d_%s_min_%d" % (mos_index, key, instance_index)),
                            "maximum_v": measures.get(
                                "m%d_%s_max_%d" % (mos_index, key, instance_index))}
                      for key in ("vgs", "vgd", "vds", "vbs")}
            measured_bias.append({"device": mos["name"], "terminals": mos,
                                  "bias_v": values})
        health = trace["instances"][instance["name"]]
        health["node_extrema"] = measured_nodes if measure_topology else None
        health["internal_node_extrema_measured"] = (
            measure_topology and len(measured_nodes) == len(graph["internal_nodes"]))
        health["mos_bias_extrema"] = measured_bias if measure_topology else None
        health["mos_bias_extrema_measured"] = (
            measure_topology and len(measured_bias) == graph["mos_count"] and all(
                all(axis["minimum_v"] is not None and axis["maximum_v"] is not None
                    for axis in mos["bias_v"].values()) for mos in measured_bias))
        health["topology_measurement_status"] = (
            "MEASURED" if measure_topology else "NOT_MEASURED_IN_THIS_RUN")
        health["bias_stress_status"] = "DIAGNOSTIC_ONLY_NO_VENDOR_ABSOLUTE_LIMIT_ASSERTED"
        health["passed"] = (health["passed"] and
                            (not measure_topology or
                             (health["internal_node_extrema_measured"] and
                              health["mos_bias_extrema_measured"])))
    pass_states = [item["passed"] for item in trace["instances"].values()]
    overall_pass = (count_check["passed"] and trace["passed"] and
                    bool(pass_states) and all(pass_states))
    return {"status": "PASS" if overall_pass else "FAIL",
            "passed": overall_pass, "cell": cell,
            "supply_v": supply_v, "temperature_c": 25,
            "load_f": list(LOADS_F), "clock_slew_ns": slew_ns,
            "method": method, "maxstep_s": maxstep_s,
            "tran_hmax_s": tran_hmax_s,
            "tran_stop_s": tran_stop_s,
            "solver_tolerances": "ngspice defaults unchanged",
            "netlist": str(netlist.resolve()), "netlist_sha256": sha256(netlist),
            "mos_count": graph["mos_count"], "ordinary_18_mos": graph["mos_count"] == 18,
            "ordinary_mos_count": count_check,
            "resistor_count": graph["resistor_count"],
            "capacitor_count": graph["capacitor_count"], "run": run,
            "trace": trace,
            "protocol": {
                "name": cell, "full_pin_stimuli": waveforms,
                "sample_expectations": [
                    {"time_s": time_ns / 1e9, "label": label,
                     "expected_q": expected}
                    for time_ns, expected, label in samples_ns],
                "comparison_start_s": power_comparison_start_s,
                "retention_windows_s": retention_windows,
                "minimum_retention_s": RETENTION_S},
            "topology_measurement": {
                "status": "MEASURED" if measure_topology else "NOT_MEASURED_IN_THIS_RUN",
                "method": "post-run accepted-point vector extrema; no circuit sense elements"
                          if measure_topology else None,
                "scope": "all parsed internal nodes and per-MOS Vgs/Vgd/Vds/Vbs"
                         if measure_topology else "omitted to retain all-point current/KCL traces efficiently",
                "load_f": list(LOADS_F) if measure_topology else [],
                "window_s": [0.0, tran_stop_s] if measure_topology else None,
                "analysis_window_s": [0.0, stop_s] if measure_topology else None},
            "bias_stress_status": "DIAGNOSTIC_ONLY_NO_VENDOR_ABSOLUTE_LIMIT_ASSERTED"}
def compare_solvers(runs, cell: str, supply_v: float):
    expected = {(slew, method, step)
                for slew in SLEWS_NS for method in METHODS
                for step in MAX_STEPS_S}
    observed = [(run.get("clock_slew_ns"), run.get("method"), run.get("maxstep_s"))
                for run in runs]
    counts = {case: observed.count(case) for case in set(observed)}
    missing = sorted(expected - set(observed))
    unexpected = sorted(set(observed) - expected, key=repr)
    duplicates = sorted((case for case, count in counts.items() if count > 1),
                        key=repr)
    cell_mismatches = [index for index, run in enumerate(runs)
                       if run.get("cell") != cell]
    matrix_complete = (not missing and not unexpected and not duplicates and
                       not cell_mismatches and len(runs) == len(expected))
    matrix = {"expected_case_count": len(expected),
              "observed_case_count": len(runs),
              "expected_cases": [list(case) for case in sorted(expected)],
              "missing_cases": [list(case) for case in missing],
              "unexpected_cases": [list(case) for case in unexpected],
              "duplicate_cases": [
                  {"case": list(case), "count": counts[case]}
                  for case in duplicates],
              "wrong_cell_run_indices": cell_mismatches,
              "passed": matrix_complete}
    comparisons, overall = [], matrix_complete

    def finite_number(value):
        return isinstance(value, (int, float)) and math.isfinite(value)

    def relative_delta(reference, candidate, floor):
        if not finite_number(reference) or not finite_number(candidate):
            return math.inf
        return abs(candidate - reference) / max(abs(reference), floor)

    for slew in SLEWS_NS:
        selected = [run for run in runs if run.get("clock_slew_ns") == slew]
        baseline = next((run for run in selected if run.get("method") == "trap"
                         and run.get("maxstep_s") == MAX_STEPS_S[0]), None)
        if (baseline is None or baseline.get("passed") is not True or
                not isinstance(baseline.get("trace"), dict) or
                "instances" not in baseline["trace"]):
            comparisons.append({"clock_slew_ns": slew, "status": "FAIL",
                                "reason": "default-trap/coarse-step baseline unavailable, failed, or unmeasured"})
            overall = False
            continue
        baseline_instances = baseline["trace"]["instances"]
        expected_loads = {"load_%gfF" % (load * 1e15) for load in LOADS_F}
        baseline_loads_complete = set(baseline_instances) == expected_loads
        for candidate in selected:
            if candidate is baseline:
                continue
            deltas = []
            good = (candidate.get("passed") is True and matrix_complete and
                    baseline_loads_complete)
            candidate_trace = candidate.get("trace")
            if not isinstance(candidate_trace, dict) or "instances" not in candidate_trace:
                comparisons.append({"clock_slew_ns": slew,
                                    "baseline_method": "default_trap",
                                    "comparison_method": candidate.get("method"),
                                    "comparison_maxstep_s": candidate.get("maxstep_s"),
                                    "reason": "comparison transient trace unavailable",
                                    "passed": False, "status": "FAIL"})
                overall = False
                continue
            candidate_instances = candidate_trace["instances"]
            candidate_loads_complete = set(candidate_instances) == expected_loads
            for load_name in sorted(expected_loads):
                reference = baseline_instances.get(load_name)
                measured = candidate_instances.get(load_name)
                if reference is None or measured is None:
                    good = False
                    deltas.append({"load": load_name, "passed": False,
                                   "reason": "complete 20fF/100fF load pair is required"})
                    continue
                ref_samples = reference["functional"]["samples"]
                new_samples = measured["functional"]["samples"]
                sample_sets_match = (
                    set(ref_samples) == set(new_samples) and bool(ref_samples) and
                    all(finite_number(ref_samples[key].get("voltage_v")) and
                        finite_number(new_samples[key].get("voltage_v"))
                        for key in ref_samples))
                if sample_sets_match:
                    q_delta = max(abs(ref_samples[key]["voltage_v"] -
                                      new_samples[key]["voltage_v"])
                                  for key in ref_samples)
                    logic_samples_match = all(
                        ref_samples[key]["observed"] == new_samples[key]["observed"]
                        and ref_samples[key]["passed"] is True
                        and new_samples[key]["passed"] is True
                        for key in ref_samples)
                else:
                    q_delta, logic_samples_match = math.inf, False
                ref_power = reference["source_power_integrals"].get(
                    "initialized_window", {})
                new_power = measured["source_power_integrals"].get(
                    "initialized_window", {})
                energy_deltas = {
                    key: relative_delta(ref_power.get(key, math.inf),
                                        new_power.get(key, math.inf), 1e-15)
                    for key in ("net_j", "gross_j", "positive_j", "negative_j")}
                ref_quiet = reference["supply_current_quiet_window"]
                new_quiet = measured["supply_current_quiet_window"]
                quiet_deltas = {
                    "ac_rms_relative": relative_delta(
                        ref_quiet.get("time_weighted_ac_rms_a", math.inf),
                        new_quiet.get("time_weighted_ac_rms_a", math.inf), 1e-12),
                    "mean_relative": relative_delta(
                        ref_quiet.get("time_weighted_mean_a", math.inf),
                        new_quiet.get("time_weighted_mean_a", math.inf), 1e-12),
                    "peak_to_peak_current_relative": relative_delta(
                        ref_quiet.get("peak_to_peak_a", math.inf),
                        new_quiet.get("peak_to_peak_a", math.inf), 1e-12)}
                ref_output_range = ref_quiet.get("output_variation_v", {}).get(
                    "peak_to_peak", math.inf)
                new_output_range = new_quiet.get("output_variation_v", {}).get(
                    "peak_to_peak", math.inf)
                output_range_delta = (
                    abs(new_output_range - ref_output_range)
                    if finite_number(ref_output_range) and finite_number(new_output_range)
                    else math.inf)
                output_range_limit = .005 * supply_v
                passes = (
                    sample_sets_match and q_delta <= .05 * supply_v and
                    logic_samples_match and
                    all(value <= .05 for value in energy_deltas.values()) and
                    all(value <= .05 for value in quiet_deltas.values()) and
                    math.isfinite(output_range_delta) and
                    output_range_delta <= output_range_limit and
                    candidate_loads_complete)
                good = good and passes
                deltas.append({
                    "load": load_name, "maximum_sample_voltage_delta_v": q_delta,
                    "logic_samples_match": logic_samples_match,
                    "sample_sets_match": sample_sets_match,
                    "initialized_source_energy_relative_deltas": energy_deltas,
                    "quiet_current_relative_deltas": quiet_deltas,
                    "quiet_output_peak_to_peak_delta_v": output_range_delta,
                    "limits": {"sample_voltage_v": .05 * supply_v,
                               "initialized_energy_relative": .05,
                               "quiet_current_relative": .05,
                               "quiet_output_peak_to_peak_v": output_range_limit},
                    "passed": passes})
            comparisons.append({"clock_slew_ns": slew,
                                "baseline_method": "default_trap",
                                "baseline_maxstep_s": MAX_STEPS_S[0],
                                "comparison_method": candidate.get("method"),
                                "comparison_maxstep_s": candidate.get("maxstep_s"),
                                "loads": deltas, "passed": good,
                                "status": "PASS" if good else "FAIL"})
            overall = overall and good
    return {"matrix_coverage": matrix, "comparisons": comparisons,
            "passed": overall,
            "interpretation": (
                "Every slew requires the complete trap/Gear2 by 200/50ps matrix. "
                "Solver comparisons use source energy only after the first confirmed "
                "capture and compare quiet-window AC RMS, mean, current variation, "
                "and output variation; no smaller-step or Gear2 result rescues a failing baseline.")}


def run_async_timing(netlist: Path, cell: str, out: Path, supply_v=5.0,
                     model_file=verify_sc_9t.MODEL):
    """Measure DFFSR assertion delay and public-Q retention through release."""
    out.mkdir(parents=True, exist_ok=False)
    ports, _ = _subckt_text(netlist, cell)
    pins = verify_sc_9t.port_map(netlist.read_text(), cell)
    required = {"D", "CLK", "S", "R", "Q", "VDD", "VSS"}
    if not required <= set(pins):
        return {"status": "UNAVAILABLE", "passed": False,
                "reason": "candidate lacks DFFSR public controls"}
    port_order = ports if all(port in pins for port in ports) else list(pins)
    measurements = []
    for phase, clock_level in (("low", 0.0), ("high", supply_v)):
        for control, expected, edge in (
                ("S", 1, "RISE"), ("R", 0, "FALL")):
            work = out / (phase + "_" + control.lower())
            work.mkdir(parents=True, exist_ok=False)
            precondition_level = 0 if control == "S" else 1
            lines = ["* DFFSR asynchronous set/reset assertion timing, research only",
                     '.lib "%s" MOS' % Path(model_file).resolve(),
                     '.include "%s"' % netlist.resolve(), ".temp 25",
                     "VDD_SRC %s 0 %s" % (pins["VDD"], spice_number(supply_v)),
                     "VSS_SENSE %s 0 0" % pins["VSS"],
                     "VD %s 0 %s" % (pins["D"], spice_number(supply_v if expected == 0 else 0.0)),
                     "VCLK %s 0 %s" % (pins["CLK"], spice_number(clock_level))]
            if control == "S":
                lines += [
                    "VS %s 0 PWL(0n %s 10n %s 10.1n 0 20n 0 20.1n %s 40n %s)" %
                    (pins["S"], spice_number(supply_v), spice_number(supply_v),
                     spice_number(supply_v), spice_number(supply_v)),
                    "VR %s 0 PWL(0n %s 1n %s 1.1n 0 3n 0 3.1n %s 40n %s)" %
                    (pins["R"], spice_number(supply_v), spice_number(supply_v),
                     spice_number(supply_v), spice_number(supply_v))]
            else:
                lines += [
                    "VR %s 0 PWL(0n %s 10n %s 10.1n 0 20n 0 20.1n %s 40n %s)" %
                    (pins["R"], spice_number(supply_v), spice_number(supply_v),
                     spice_number(supply_v), spice_number(supply_v)),
                    "VS %s 0 PWL(0n %s 1n %s 1.1n 0 3n 0 3.1n %s 40n %s)" %
                    (pins["S"], spice_number(supply_v), spice_number(supply_v),
                     spice_number(supply_v), spice_number(supply_v))]
            q = pins["Q"]
            waveform = work / "async.dat"
            lines += ["XDUT " + " ".join(pins[pin] for pin in port_order) + " " + cell,
                      ".measure tran async_delay TRIG v(%s) VAL=%s FALL=1 TARG v(%s) VAL=%s %s=1" %
                      (pins[control], spice_number(.5 * supply_v),
                       q, spice_number(.5 * supply_v), edge),
                      ".tran 10p 40n 0 10p", ".control", "set num_threads=1",
                      "set numdgt=17", "set wr_singlescale", "set wr_vecnames", "run",
                      "wrdata %s v(%s) v(%s) v(%s) v(%s)" %
                      (waveform.resolve(), q, pins["CLK"], pins["S"], pins["R"]),
                      "quit", ".endc", ".end"]
            circuit = work / "async.cir"
            circuit.write_text("\n".join(lines) + "\n")
            run = run_process(["ngspice", "-b", circuit], work,
                              work / "ngspice.log", spice=True)
            match = re.search(r"(?im)^async_delay\s*=\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?)",
                              run["output"])
            observations, trace_error = {}, None
            if waveform.is_file():
                try:
                    rows = [[float(value) for value in line.split()]
                            for line in waveform.read_text().splitlines()[1:] if line.strip()]
                    checks = {"precondition": (5e-9, precondition_level),
                              "asserted": (15e-9, expected),
                              "released_no_clock_edge": (25e-9, expected)}
                    for label, (time_s, expected_level) in checks.items():
                        voltage = verify_sc_9t.interpolate(rows, time_s, 1)
                        observed = 1 if voltage >= .96 * supply_v else (
                            0 if voltage <= .04 * supply_v else None)
                        observations[label] = {"time_s": time_s, "expected": expected_level,
                                               "voltage_v": voltage, "observed": observed,
                                               "passed": observed == expected_level}
                except Exception as error:
                    trace_error = "%s: %s" % (type(error).__name__, error)
            else:
                trace_error = "ngspice waveform is missing"
            passed = (run["returncode"] == 0 and match is not None and
                      float(match.group(1)) > 0 and trace_error is None and
                      all(item["passed"] for item in observations.values()))
            measurements.append({"clock_phase": phase, "control": control,
                                 "expected_q": expected,
                                 "delay_s": float(match.group(1)) if match else None,
                                 "public_q_observations": observations,
                                 "trace_error": trace_error,
                                 "release_behavior": "held through release with no intervening clock edge",
                                 "passed": passed, "run": run,
                                 "waveform": str(waveform.resolve())})
    return {"status": "MEASURED", "passed": all(item["passed"] for item in measurements),
            "measurements": measurements,
            "scope": "active-low assertion plus release hold; no setup/hold/recovery/removal limits or Liberty claims"}


def run_sensitivity(netlist: Path, specs, model_file: Path, corner_file: Path,
                    output_dir: Path, cells):
    results = []
    disclaimer_lines = []
    for path in (model_file, corner_file):
        if path.is_file():
            with path.open(encoding="utf-8", errors="replace") as stream:
                for line in stream:
                    if re.search(r"temperature parameters are not included|temperature.*not included|available later",
                                 line, re.I):
                        disclaimer_lines.append({"file": str(path.resolve()),
                                                 "header_line": line.strip("* \t\r\n")})
                    if re.match(r"\s*\.lib\s+MOS\b", line, re.I):
                        break
    for name in cells:
        if name not in specs:
            results.append({"cell": name, "status": "UNAVAILABLE", "passed": False,
                            "reason": "cell is absent from candidate manifest"})
            continue
        spec = specs[name]
        for supply_v, temperature_c in ((4.5, 25.0), (5.0, 0.0),
                                        (5.0, 25.0), (5.0, 85.0),
                                        (4.5, 0.0), (4.5, 85.0)):
            label = "nominal_%.1fV_%gC" % (supply_v, temperature_c)
            work = output_dir / name / label
            work.mkdir(parents=True, exist_ok=False)
            netlist = Path(netlist)
            try:
                functional = verify_sc_9t.functional_simulation(
                    netlist, spec, work, model_path=model_file, model_section="MOS",
                    supply_v=supply_v, temperature_c=temperature_c, load_f=20e-15)
            except Exception as error:
                functional = {"passed": False, "error": "%s: %s" %
                              (type(error).__name__, error)}
            results.append({"cell": name, "label": label, "supply_v": supply_v,
                            "temperature_c": temperature_c, "model": str(model_file.resolve()),
                            "model_section": "MOS", "temperature_scope": "SENSITIVITY_ONLY_VENDOR_CALIBRATION_UNAVAILABLE",
                            "extracted_rc_temperature_scope": "FIXED_NOMINAL_MAGIC_RC_NO_VENDOR_TEMP_COEFFICIENTS",
                            "functional": functional, "passed": functional.get("passed") is True})
        if not corner_file.is_file():
            for corner in CORNER_NAMES:
                results.append({"cell": name, "corner": corner, "status": "UNAVAILABLE",
                                "passed": False, "reason": "official corner entrypoint is absent"})
            continue
        base_model = corner_file.parent / "05cmos_mosfet_corner.lib"
        for corner in CORNER_NAMES:
            label = "corner_%s_5V25C" % corner
            work = output_dir / name / label
            work.mkdir(parents=True, exist_ok=False)
            corner_result = {"cell": name, "corner": corner, "supply_v": 5.0,
                             "temperature_c": 25.0, "model": str(corner_file.resolve()),
                             "model_section": corner,
                             "temperature_scope": "SENSITIVITY_ONLY_VENDOR_CALIBRATION_UNAVAILABLE",
                             "extracted_rc_temperature_scope": "FIXED_NOMINAL_MAGIC_RC_NO_VENDOR_TEMP_COEFFICIENTS"}
            if not base_model.is_file():
                corner_result.update(status="UNAVAILABLE", passed=False,
                                     reason="official relative MOS base file is absent")
            else:
                link = work / base_model.name
                link.symlink_to(base_model.resolve())
                corner_result["relative_include_symlink"] = str(link.resolve())
                try:
                    functional = verify_sc_9t.functional_simulation(
                        netlist, spec, work, model_path=corner_file,
                        model_section=corner, supply_v=5.0, temperature_c=25.0,
                        load_f=20e-15)
                except Exception as error:
                    functional = {"passed": False, "error": "%s: %s" %
                                  (type(error).__name__, error)}
                corner_result.update(status="MEASURED", functional=functional,
                                     passed=functional.get("passed") is True)
            if name == "DFFSRX1":
                no_load_work = output_dir / name / (
                    "corner_%s_5V25C_no_external_load_simultaneous_release" % corner)
                no_load_work.mkdir(parents=True, exist_ok=False)
                no_load = {"status": "UNAVAILABLE", "passed": False,
                           "external_output_load_f": 0.0,
                           "load_semantics": "no external CLOAD; extracted intrinsic capacitance retained",
                           "extracted_rc_temperature_scope": "FIXED_NOMINAL_MAGIC_RC_NO_VENDOR_TEMP_COEFFICIENTS"}
                if base_model.is_file():
                    no_load_link = no_load_work / base_model.name
                    no_load_link.symlink_to(base_model.resolve())
                    no_load["relative_include_symlink"] = str(no_load_link.resolve())
                    try:
                        no_load_function = verify_sc_9t.functional_simulation(
                            netlist, spec, no_load_work, model_path=corner_file,
                            model_section=corner, supply_v=5.0, temperature_c=25.0,
                            load_f=0.0)
                    except Exception as error:
                        no_load_function = {"passed": False,
                                            "error": "%s: %s" %
                                            (type(error).__name__, error)}
                    required_release_samples = {
                        "%s_simultaneous_release_%s" % (phase, point)
                        for phase in ("low", "high")
                        for point in ("set_assert", "both_asserted", "hold")}
                    observed_samples = {row.get("stimulus"): row
                                        for row in no_load_function.get("samples", [])}
                    release_samples = {
                        label: observed_samples.get(label)
                        for label in sorted(required_release_samples)}
                    release_passed = all(
                        item is not None and item.get("passed") is True
                        for item in release_samples.values())
                    no_load.update(status="MEASURED", functional=no_load_function,
                                   simultaneous_release_samples=release_samples,
                                   passed=(no_load_function.get("passed") is True and
                                           release_passed))
                corner_result["no_external_load_simultaneous_release"] = no_load
                corner_result["passed"] = (corner_result.get("passed") is True and
                                           no_load["passed"] is True)
            results.append(corner_result)
    return {"measurements": results, "passed": bool(results) and all(
                item.get("passed") is True for item in results),
            "vendor_temperature_disclaimers": disclaimer_lines,
            "temperature_calibration_status": "UNSUPPORTED_VENDOR_HEADER_NO_CALIBRATED_TEMPERATURE_CLAIM",
            "extracted_rc_temperature_scope": "FIXED_NOMINAL_ALL_NET_MAGIC_RC_NO_VENDOR_TEMP_COEFFICIENTS",
            "process_bias_limits": "UNAVAILABLE_NOT_INFERRED"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library-dir", type=Path, required=True,
                        help="ordinary generated candidate library directory")
    parser.add_argument("--output-dir", type=Path, required=True,
                        help="fresh evidence directory; existing paths are never overwritten")
    parser.add_argument("--model-file", type=Path,
                        default=ROOT / "libs.tech/models/05cmos_model_260210.lib")
    parser.add_argument("--corner-model-file", type=Path,
                        default=ROOT / "libs.tech/models/05cmos_mosfet_corner_260210.lib")
    parser.add_argument("--cells", default=",".join(STORAGE_CELLS),
                        help="comma-separated storage cells for extraction/nominal functional checks")
    parser.add_argument("--numerical-cells", default=",".join(DEFAULT_NUMERICAL),
                        help="comma-separated storage cells requiring a full solver/step matrix")
    parser.add_argument("--sensitivity-cells", default=",".join(DEFAULT_SENSITIVITY),
                        help="representative storage cells for supply, temperature and process corners")
    args = parser.parse_args(argv)
    library, out = args.library_dir.resolve(), args.output_dir.resolve()
    model_file, corner_file = args.model_file.resolve(), args.corner_model_file.resolve()
    if out.exists():
        raise FileExistsError("evidence directory already exists; use a new --output-dir")
    manifest_path = library / "manifest.json"
    cdl = library / "cdl" / (LIBRARY + ".cdl")
    gds = library / "gds" / (LIBRARY + ".gds")
    if not manifest_path.is_file() or not cdl.is_file() or not gds.is_file():
        raise FileNotFoundError("--library-dir must contain manifest.json, cdl/ and gds/ for " + LIBRARY)
    manifest = json.loads(manifest_path.read_text())
    manifest_cells = manifest.get("cells", [])
    specs = {item["name"]: item for item in manifest_cells}
    manifest_names = [item.get("name") for item in manifest_cells]
    public_pin_checks = {
        cell: {"expected": sorted(expected),
               "observed": sorted(specs[cell].get("pins", {})) if cell in specs else [],
               "passed": cell in specs and set(specs[cell].get("pins", {})) == expected}
        for cell, expected in STORAGE_PORTS.items()}
    candidate_integrity = {
        "manifest_cell_count": len(manifest_cells), "required_cell_count": 41,
        "unique_cell_names": len(set(manifest_names)) == len(manifest_names),
        "storage_public_pin_contracts": public_pin_checks,
        "passed": len(manifest_cells) == 41 and
                  len(set(manifest_names)) == len(manifest_names) and
                  all(check["passed"] for check in public_pin_checks.values())}
    requested = [item for item in args.cells.split(",") if item]
    numerical_cells = [item for item in args.numerical_cells.split(",") if item]
    sensitivity_cells = [item for item in args.sensitivity_cells.split(",") if item]
    invalid = (set(requested) | set(numerical_cells) | set(sensitivity_cells)) - set(STORAGE_CELLS)
    if invalid:
        parser.error("unsupported storage cell name(s): " + ", ".join(sorted(invalid)))
    out.mkdir(parents=True)
    result = {"schema": "ETRI050_SC9T_STORAGE_ELECTRICAL_QUALIFICATION_1",
              "status": "RUNNING", "library": str(library),
              "candidate_integrity": candidate_integrity,
              "candidate_artifacts": {"manifest": str(manifest_path),
                                      "manifest_sha256": sha256(manifest_path),
                                      "cdl": str(cdl), "cdl_sha256": sha256(cdl),
                                      "gds": str(gds), "gds_sha256": sha256(gds)},
              "models": {"nominal": str(model_file),
                         "nominal_sha256": sha256(model_file) if model_file.is_file() else None,
                         "official_corner": str(corner_file),
                         "official_corner_sha256": sha256(corner_file) if corner_file.is_file() else None,
                         "temperature_calibration": "UNSUPPORTED_VENDOR_HEADER_NO_CALIBRATED_TEMPERATURE_CLAIM",
                         "extracted_rc_temperature_scope": "FIXED_NOMINAL_ALL_NET_MAGIC_RC_NO_VENDOR_TEMP_COEFFICIENTS",
                         "absolute_process_bias_limits": "UNAVAILABLE_NOT_INFERRED"},
              "configuration": {"requested_storage_cells": requested,
                                "numerical_cells": numerical_cells,
                                "sensitivity_cells": sensitivity_cells,
                                "storage_slew_ns": SLEWS_NS,
                                "storage_load_f": LOADS_F,
                                "solver_methods": METHODS,
                                "maximum_steps_s": MAX_STEPS_S,
                                "retention_s": RETENTION_S,
                                "ngspice_threads": 1, "worker_count": 1,
                                "solver_tolerances": "ngspice defaults unchanged",
                                "no_initial_conditions_or_uic": True,
                                "formal_liberty": "PROHIBITED"},
              "cells": {}, "storage_numerical_health": {},
              "environmental_sensitivity": {},
              "limitations": ["vendor temperature calibration is unavailable",
                              "nominal Magic-extracted resistance and capacitance are held fixed at every supply/temperature/corner; no vendor RC temperature coefficients were available",
                              "no absolute process bias/stress limits are inferred",
                              "MagicRC and SPICE evidence is diagnostic, not calibrated vendor PEX signoff",
                              "no setup/hold/recovery/removal characterization or formalLiberty"]}
    save_json(out / "summary.json", result)
    for name in requested:
        cell_result = {"cell": name, "status": "RUNNING"}
        result["cells"][name] = cell_result
        save_json(out / "summary.json", result)
        if name not in specs:
            cell_result.update(status="UNAVAILABLE", passed=False,
                               reason="cell absent from candidate manifest")
            continue
        try:
            physical = verify_sc_9t.verify_cell(
                library, gds, specs[name], out / "physical", electrical=True,
                model_path=model_file)
        except Exception as error:
            physical = {"passed": False, "error": "%s: %s" %
                        (type(error).__name__, error)}
        cell_result["physical_and_cap_pex"] = physical
        rc = extract_all_net_rc(gds, name, out / "magic_rc" / name)
        cell_result["magic_all_net_rc"] = rc
        count_check = _ordinary_mos_count_check(
            name, rc.get("topology", {}).get("mos_count"))
        cell_result["ordinary_mos_count"] = count_check
        if rc.get("passed") is True and rc.get("netlist"):
            rc_netlist = Path(rc["netlist"])
            cell_result["rc_netlist_sha256"] = rc.get("netlist_sha256")
            try:
                nominal = verify_sc_9t.functional_simulation(
                    rc_netlist, specs[name], out / "nominal_rc_function" / name,
                    model_path=model_file, model_section="MOS", supply_v=5.0,
                    temperature_c=25.0, load_f=24.17e-15)
            except Exception as error:
                nominal = {"passed": False, "error": "%s: %s" %
                           (type(error).__name__, error)}
        else:
            nominal = {"passed": False, "status": "UNAVAILABLE_OR_RC_FAILED",
                       "reason": "actual all-net MagicRC netlist is required; schematic fallback prohibited"}
        cell_result["all_net_rc_nominal_function"] = nominal
        if name == "DFFSRX1" and rc.get("passed") is True:
            try:
                cell_result["async_timing"] = run_async_timing(
                    Path(rc["netlist"]), name, out / "async_timing" / name,
                    model_file=model_file)
            except Exception as error:
                cell_result["async_timing"] = {"status": "FAIL", "passed": False,
                                               "error": "%s: %s" %
                                               (type(error).__name__, error)}
        cell_result["passed"] = (physical.get("passed") is True and
                                 rc.get("passed") is True and count_check["passed"] and
                                 nominal.get("passed") is True and
                                 cell_result.get("async_timing", {}).get("passed", True))
        cell_result["status"] = "PASS" if cell_result["passed"] else "FAIL"
        save_json(out / "summary.json", result)
    for cell in numerical_cells:
        cell_health = {"cell": cell, "status": "RUNNING", "runs": []}
        result["storage_numerical_health"][cell] = cell_health
        save_json(out / "summary.json", result)
        rc = result.get("cells", {}).get(cell, {}).get("magic_all_net_rc", {})
        if cell not in specs or rc.get("passed") is not True:
            cell_health.update(status="UNAVAILABLE", passed=False,
                               reason="actual all-net MagicRC candidate extraction did not pass")
            continue
        rc_netlist = Path(rc["netlist"])
        graph = topology(rc_netlist, cell)
        runs = []
        for slew_ns in SLEWS_NS:
            for method in METHODS:
                for maxstep_s in MAX_STEPS_S:
                    label = "%s_%gps_%gns" % (
                        method, maxstep_s * 1e12, slew_ns)
                    measure_topology = (slew_ns == SLEWS_NS[0] and
                                        method == METHODS[0] and
                                        maxstep_s == MAX_STEPS_S[0])
                    try:
                        measured = run_current_case(
                            rc_netlist, cell, graph, 5.0, slew_ns, maxstep_s,
                            method, out / "numerical" / cell / label, model_file,
                            measure_topology)
                    except Exception as error:
                        measured = {"status": "FAIL", "passed": False, "cell": cell,
                                    "clock_slew_ns": slew_ns, "method": method,
                                    "maxstep_s": maxstep_s,
                                    "error": "%s: %s" % (type(error).__name__, error)}
                    runs.append(measured)
                    cell_health["runs"] = runs
                    save_json(out / "summary.json", result)
        topology_run = next((run for run in runs
                             if run.get("topology_measurement", {}).get("status") == "MEASURED"),
                            None)
        topology_per_load = {}
        if topology_run is not None and isinstance(topology_run.get("trace"), dict):
            topology_per_load = {
                name: {"internal_node_extrema_measured":
                           details.get("internal_node_extrema_measured"),
                       "mos_bias_extrema_measured":
                           details.get("mos_bias_extrema_measured")}
                for name, details in topology_run["trace"].get("instances", {}).items()}
        cell_health["topology_measurement"] = {
            "status": "MEASURED" if topology_run is not None else "UNAVAILABLE",
            "passed": topology_run is not None and topology_run.get("passed") is True,
            "scope": "one full-duration default-trap/coarse-step nominal run per cell; both load instances",
            "condition": ({"supply_v": topology_run.get("supply_v"),
                           "temperature_c": topology_run.get("temperature_c"),
                           "clock_slew_ns": topology_run.get("clock_slew_ns"),
                           "method": topology_run.get("method"),
                           "maxstep_s": topology_run.get("maxstep_s"),
                           "load_f": topology_run.get("topology_measurement", {}).get("load_f"),
                           "window_s": topology_run.get("topology_measurement", {}).get("window_s")}
                          if topology_run is not None else None),
            "per_load_completeness": topology_per_load}
        comparisons = compare_solvers(runs, cell, 5.0)
        cell_health.update(status="PASS" if comparisons["passed"] and
                           all(run.get("passed") is True for run in runs) else "FAIL",
                           runs=runs, solver_comparison=comparisons,
                           passed=comparisons["passed"] and bool(runs) and
                           all(run.get("passed") is True for run in runs),
                           interpretation=("All six storage cells require every load, slew, solver and step; "
                                           "full internal-node/MOS-bias extrema are measured on one "
                                           "full-duration default-trap/coarse-step run per cell."))
        save_json(out / "summary.json", result)
    if sensitivity_cells:
        sensitivity_netlists = {}
        for name in sensitivity_cells:
            rc = result.get("cells", {}).get(name, {}).get("magic_all_net_rc", {})
            if rc.get("passed") is True:
                sensitivity_netlists[name] = Path(rc["netlist"])
        # The ordinary timing/sensitivity protocol uses the same per-cell RC
        # candidate; run_sensitivity takes one common netlist, so retain a
        # complete per-cell sweep without changing candidate topology.
        sweeps = []
        for name in sensitivity_cells:
            rc_netlist = sensitivity_netlists.get(name)
            if rc_netlist is None:
                sweeps.append({"cell": name, "status": "UNAVAILABLE", "passed": False,
                               "reason": "actual all-net MagicRC candidate extraction did not pass"})
                continue
            one = run_sensitivity(rc_netlist, specs, model_file, corner_file,
                                  out / "sensitivity" / name, [name])
            sweeps.append({"cell": name, **one})
        result["environmental_sensitivity"] = {
            "cells": sweeps,
            "passed": bool(sweeps) and all(item.get("passed") is True for item in sweeps),
            "interpretation": "Measured function and rail response only; all sensitivity runs reuse nominal extracted R/C without vendor temperature coefficients, and vendor MOS temperature calibration is unavailable; this does not establish safe operating limits."}
    else:
        result["environmental_sensitivity"] = {"status": "NOT_REQUESTED", "passed": False}
    cell_pass = bool(requested) and all(result["cells"].get(name, {}).get("passed") is True
                                        for name in requested)
    all_storage_cells_requested = (
        len(numerical_cells) == len(STORAGE_CELLS) and
        len(set(numerical_cells)) == len(STORAGE_CELLS) and
        set(numerical_cells) == set(STORAGE_CELLS))
    numerical_pass = (all_storage_cells_requested and
                      all(result["storage_numerical_health"].get(name, {}).get("passed") is True
                          for name in STORAGE_CELLS))
    result["numerical_scope"] = {
        "scope": "FULL_ALL_SIX_STORAGE_CELLS" if all_storage_cells_requested
                 else "SMOKE_PARTIAL_CELL_SELECTION",
        "expected_cells": list(STORAGE_CELLS),
        "requested_cells": numerical_cells,
        "all_cells_covered": all_storage_cells_requested,
        "passed": numerical_pass}
    sensitivity_pass = (bool(sensitivity_cells) and
                        result["environmental_sensitivity"].get("passed") is True)
    result["candidate_integrity_scope"] = {
        "passed": candidate_integrity["passed"],
        "status": "PASS" if candidate_integrity["passed"] else "FAIL"}
    result["functional_and_physical_scope"] = {"passed": cell_pass,
                                               "status": "PASS" if cell_pass else "FAIL"}
    result["numerical_health_scope"] = {"passed": numerical_pass,
                                       "status": "PASS" if numerical_pass else "FAIL"}
    result["sensitivity_scope"] = {"passed": sensitivity_pass,
                                  "status": "PASS" if sensitivity_pass else "FAIL"}
    scopes_pass = (candidate_integrity["passed"] and cell_pass and
                   numerical_pass and sensitivity_pass)
    result["status"] = "DIAGNOSTIC_PASS" if scopes_pass else "DIAGNOSTIC_FAIL"
    result["signoff_status"] = "NOT_VENDOR_SIGNOFF"
    save_json(out / "summary.json", result)
    print("Storage electrical diagnostics: %s %s" % (result["status"], out / "summary.json"))
    return 0 if result["status"] == "DIAGNOSTIC_PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
