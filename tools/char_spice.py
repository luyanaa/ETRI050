#!/usr/bin/env python3
"""SPICE characterisation of the 9T cell library (ngspice).

For every combinational cell this builds one deck per input slew in which the
cell is instantiated once per output load, so a single transient run yields the
whole load sweep. It measures, for every toggling input and every output,

    cell_rise / cell_fall      input 50 % -> output 50 %
    rise_transition / fall_transition   10 %..90 % of the output swing

and stores the raw numbers as JSON. Nothing here is a signoff claim: the
transistor cards are the study models from libs.tech/models and the flow exists
to give the P&R experiments a consistent delay estimate.

    python3 tools/char_spice.py --cells INVX1,NAND2X1 --output audit/char_2026-10-25
"""
from __future__ import annotations

import argparse
import itertools
import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "libs.ref" / "ETRI050_gen_sc_9t"
LIBRARY = "ETRI050_gen_sc_9t"
MODEL = ROOT / "libs.tech" / "models" / "05cmos_model_260210.lib"
SUPPLY = 5.0
TEMPERATURE_C = 25.0
LOADS_F = (5.0, 10.0, 20.0)
SLEWS_S = (1e-10, 5e-10)
_SPICE_ENV = {**os.environ, "OMP_NUM_THREADS": "1"}

# Static values for the other inputs during a Cin ramp. DFFSR set/reset
# controls are both active-low and are deasserted high.
CIN_HOLD_HIGH = {"A", "B", "C", "D", "S", "R", "EN", "CLK", "RB", "SB"}


def _manifest_cells(manifest):
    return {item["name"]: item for item in manifest.get("cells", [])}


def _parse_expression(text):
    tokens = re.findall(r"1'[bB][01zZxX]|[A-Za-z_]\w*|[01]|[()?:~!&|^]", text)
    if "".join(tokens).replace(" ", "") != re.sub(r"\s+", "", text):
        raise ValueError("unsupported Verilog expression: %s" % text)
    position = 0

    def take(expected=None):
        nonlocal position
        token = tokens[position] if position < len(tokens) else None
        if expected is not None and token != expected:
            raise ValueError("expected %s in Verilog expression %s" % (expected, text))
        if token is not None:
            position += 1
        return token

    def primary():
        token = take()
        if token == "(":
            value = conditional()
            take(")")
            return value
        if token is None:
            raise ValueError("incomplete Verilog expression: %s" % text)
        if token.startswith("1'b"):
            return ("const", token[-1].lower())
        if token in ("0", "1"):
            return ("const", token)
        if re.match(r"[A-Za-z_]", token):
            return ("var", token)
        raise ValueError("unexpected token %s in Verilog expression %s" % (token, text))

    def unary():
        token = tokens[position] if position < len(tokens) else None
        if token in ("~", "!"):
            take()
            return ("not", unary())
        return primary()

    def binary(lower, operators):
        value = lower()
        while position < len(tokens) and tokens[position] in operators:
            operator = take()
            value = ({"&": "and", "|": "or", "^": "xor"}[operator],
                     value, lower())
        return value

    def conjunction():
        return binary(unary, {"&"})

    def exclusive_or():
        return binary(conjunction, {"^"})

    def disjunction():
        return binary(exclusive_or, {"|"})

    def conditional():
        condition = disjunction()
        if position < len(tokens) and tokens[position] == "?":
            take("?")
            when_true = conditional()
            take(":")
            when_false = conditional()
            return ("mux", condition, when_true, when_false)
        return condition

    expression = conditional()
    if position != len(tokens):
        raise ValueError("trailing tokens in Verilog expression: %s" % text)
    return expression


def _verilog_functions(source):
    functions = {}
    for match in re.finditer(r"\bassign\s+([A-Za-z_]\w*)\s*=\s*(.*?);",
                             source or "", re.S):
        try:
            functions[match.group(1)] = _parse_expression(match.group(2))
        except ValueError:
            continue
    return functions


def _eval_expression(expression, values):
    operator = expression[0]
    if operator == "const":
        return {"0": False, "1": True, "z": "z", "x": "x"}[expression[1]]
    if operator == "var":
        return bool(values[expression[1]])
    if operator == "not":
        value = _eval_expression(expression[1], values)
        return not value if isinstance(value, bool) else value
    if operator == "mux":
        condition = _eval_expression(expression[1], values)
        if not isinstance(condition, bool):
            return "x"
        return _eval_expression(expression[2] if condition else expression[3], values)
    left = _eval_expression(expression[1], values)
    right = _eval_expression(expression[2], values)
    if not isinstance(left, bool) or not isinstance(right, bool):
        return "x"
    if operator == "and":
        return left and right
    if operator == "or":
        return left or right
    return left != right


def _liberty_expression(expression):
    operator = expression[0]
    if operator == "const":
        if expression[1] not in ("0", "1"):
            raise ValueError("high impedance is not a Boolean Liberty function")
        return expression[1]
    if operator == "var":
        return expression[1]
    if operator == "not":
        child = _liberty_expression(expression[1])
        return "!" + child if re.match(r"^[A-Za-z_]\w*$", child) else "!(" + child + ")"
    if operator == "mux":
        condition, when_true, when_false = (
            _liberty_expression(value) for value in expression[1:])
        return "((%s & %s) | (!(%s) & %s))" % (
            condition, when_true, condition, when_false)
    symbol = {"and": "&", "or": "|", "xor": "^"}[operator]
    return "(%s %s %s)" % (_liberty_expression(expression[1]), symbol,
                           _liberty_expression(expression[2]))


def _output_function(expression):
    """Return a Liberty data function and optional high-impedance condition."""
    if expression[0] == "mux":
        condition, when_true, when_false = expression[1:]
        if when_true == ("const", "z"):
            return _liberty_expression(when_false), _liberty_expression(condition)
        if when_false == ("const", "z"):
            condition_text = _liberty_expression(condition)
            disabled = (_liberty_expression(condition[1])
                        if condition[0] == "not" else "!" + condition_text)
            return _liberty_expression(when_true), disabled
    return _liberty_expression(expression), None


def parse_cdl(text, manifest):
    """Parse CDL ports in order and attach manifest directions/functions."""
    metadata = _manifest_cells(manifest)
    cells = {}
    for match in re.finditer(r"^\.SUBCKT\s+(\S+)\s+([^\n]*)\n(.*?)^\.ENDS\s+\1",
                             text, re.M | re.S | re.I):
        name, ports, body = match.group(1), match.group(2).split(), match.group(3)
        spec = metadata.get(name)
        if spec is None:
            raise ValueError("manifest has no cell metadata for %s" % name)
        pins = spec.get("pins", {})
        directions = {}
        for port in ports:
            pin = pins.get(port)
            if pin is None or "direction" not in pin:
                raise ValueError("manifest has no direction for %s.%s" % (name, port))
            directions[port] = pin["direction"].upper()
        cells[name] = {
            "name": name,
            "ports": ports,
            "body": body.strip(),
            "directions": directions,
            "inputs": [p for p in ports if directions[p] == "INPUT"],
            "outputs": [p for p in ports if directions[p] == "OUTPUT"],
            "functions": _verilog_functions(spec.get("verilog", "")),
        }
    return cells


def sequential_clock(cell):
    """Return CLK/EN only for a D-to-Q storage cell, not an enabled buffer."""
    if "D" not in cell["inputs"] or "Q" not in cell["outputs"]:
        return None
    if "CLK" in cell["inputs"]:
        return "CLK"
    if "EN" in cell["inputs"]:
        return "EN"
    return None


def is_sequential(cell):
    return sequential_clock(cell) is not None


def _clock_edge(cell, clock):
    return "falling" if clock == "CLK" and cell == "DFFNEGX1" else "rising"


def _normal_mode_level(port):
    if port in {"S", "R", "SB", "RB"}:
        return "{supply}"
    return "0"


def build_seq_deck(name, cell, clock, outs, slew=1e-10, period=4e-9):
    """Build a D-to-Q deck with D high before its first active capture edge."""
    ports = [p for p in cell["ports"] if p not in ("VDD", "VSS")]
    # Align the active capture schedule for both polarities, leaving the same
    # complete final phase inside the transient window.
    initial, active = (("{supply}", "0") if _clock_edge(name, clock) == "falling"
                       else ("0", "{supply}"))
    lines = ["* %s clock-to-output characterisation" % name,
             ".lib %s MOS" % MODEL,
             ".include %s" % (LIB / "cdl" / (LIBRARY + ".cdl")),
             ".temp %g" % TEMPERATURE_C,
             ".param supply=%g" % SUPPLY,
             "VDD vdd 0 {supply}",
             "V%s %s 0 PULSE(%s %s 1n %.6g %.6g %.6g %.6g)"
             % (clock, clock, initial, active, slew, slew, period / 2, period),
             "VD D 0 PULSE(0 {supply} 0n %.6g %.6g %.6g %.6g)"
             % (slew, slew, period, 2 * period)]
    for port in ports:
        if port in outs or port in (clock, "D"):
            continue
        lines.append("V%s %s 0 DC %s" % (port, port, _normal_mode_level(port)))
    nets = []
    for index, load in enumerate(LOADS_F):
        mapping = " ".join("%s_%d" % (p, index) if p in outs else p for p in ports)
        lines.append("X%d %s vdd 0 %s" % (index, mapping, name))
        for port in outs:
            lines.append("C%s_%d %s_%d 0 %gf" % (port, index, port, index, load))
            nets.append("v(%s_%d)" % (port, index))
    # Parallelize independent small decks, not each BSIM3 device load.
    lines.extend([".tran 5p %.3g" % (6 * period), ".control", "set num_threads=1", "run",
                  "wrdata %%WAVEFORM%% v(%s) %s" % (clock, " ".join(nets)),
                  "quit", ".endc", ".end"])
    return "\n".join(lines) + "\n"


def _crossings(samples, level, rising=None):
    found = []
    previous = None
    for time, value in samples:
        if previous is not None:
            t0, v0 = previous
            is_rising = v0 < level <= value
            is_falling = v0 > level >= value
            if (is_rising or is_falling) and (rising is None or rising == is_rising):
                found.append((t0 + (level - v0) * (time - t0) / (value - v0),
                              is_rising))
        previous = (time, value)
    return found


def _point_key(point):
    return (point.get("cell"), point.get("input"), point.get("output"),
            point.get("kind"), point.get("load_f"), point.get("slew_s"),
            point.get("timing_type"))


def _deduplicate_points(points):
    unique = {}
    for point in points:
        unique.setdefault(_point_key(point), point)
    return list(unique.values())


def _merge_points(*groups):
    merged = {}
    for group in groups:
        for point in group:
            merged[_point_key(point)] = point
    return list(merged.values())


def crossing(samples, level, rising=True, after=0.0):
    return next((time for time, direction in _crossings(samples, level, rising)
                 if time >= after), None)


def _expected_polarities(cell, toggling, condition):
    expected = {}
    for output in cell["outputs"]:
        expression = cell["functions"].get(output)
        if expression is None:
            continue
        base = dict(condition)
        base[toggling] = 0
        low = _eval_expression(expression, base)
        base[toggling] = 1
        high = _eval_expression(expression, base)
        if isinstance(low, bool) and isinstance(high, bool) and low != high:
            expected[output] = {
                "rising": "rising" if high else "falling",
                "falling": "falling" if high else "rising",
            }
    return expected


def _transition_time(samples, event_time, rising):
    if rising:
        starts = [time for time, _ in _crossings(samples, 0.1 * SUPPLY, True)
                  if time <= event_time]
        ends = [time for time, _ in _crossings(samples, 0.9 * SUPPLY, True)
                if time >= event_time]
    else:
        starts = [time for time, _ in _crossings(samples, 0.9 * SUPPLY, False)
                  if time <= event_time]
        ends = [time for time, _ in _crossings(samples, 0.1 * SUPPLY, False)
                if time >= event_time]
    if not starts or not ends:
        return None
    start, end = max(starts), min(ends)
    return end - start if end >= start else None




def analyse_seq(columns, cell, clock, outs):
    """Return cell/input/output/kind/load/slew/value records after active edges.

    Sequential records include the related CLK/EN pin in `input` and the
    triggering Liberty edge in `timing_type`; slew_s is None for fixed-slew arcs.
    """
    results = []
    if not columns or 0 not in columns:
        return results
    clock_edges = _crossings(columns[0], SUPPLY / 2)
    active_rising = _clock_edge(cell, clock) == "rising"
    active_edges = [(time, rising) for time, rising in clock_edges
                    if rising == active_rising]
    column = 1
    for index, load in enumerate(LOADS_F):
        for port in outs:
            if column not in columns:
                return results
            trace = columns[column]
            column += 1
            output_edges = _crossings(trace, SUPPLY / 2)
            for edge, _ in active_edges:
                # The next clock transition is the end of this capture window;
                # never attach an inactive-edge or half-cycle output event.
                stop = next((time for time, _ in clock_edges if time > edge), None)
                if stop is None:
                    continue
                events = [(time, rising) for time, rising in output_edges
                          if edge <= time < stop]
                if not events:
                    continue
                target, rising = min(events, key=lambda event: event[0])
                transition = _transition_time(trace, target, rising)
                base = {"cell": cell, "input": clock, "output": port,
                        "timing_type": "rising_edge" if active_rising else "falling_edge",
                        "load_f": load, "slew_s": None}
                results.append(dict(base, kind="drise" if rising else "dfall",
                                    value=target - edge))
                if transition is not None:
                    results.append(dict(base,
                                        kind="trans_rise" if rising else "trans_fall",
                                        value=transition))
    return _deduplicate_points(results)


def build_cin_deck(name, cell, pin, period=1e-6):
    """Charge-based input capacitance: integrate the pin current over a slow ramp."""
    ports = [p for p in cell["ports"] if p not in ("VDD", "VSS")]
    outs = cell["outputs"]
    lines = ["* %s input capacitance on %s" % (name, pin),
             ".lib %s MOS" % MODEL,
             ".include %s" % (LIB / "cdl" / (LIBRARY + ".cdl")),
             ".temp %g" % TEMPERATURE_C,
             ".param supply=%g" % SUPPLY,
             "VDD vdd 0 {supply}",
             "VRAMP src 0 PWL(0 0 %.6g {supply})" % period,
             "VSENSE src %s 0" % pin]
    for port in ports:
        if port in outs or port == pin:
            continue
        level = "{supply}" if port in CIN_HOLD_HIGH else "0"
        lines.append("V%s %s 0 DC %s" % (port, port, level))
    nets = " ".join("%s_n" % p if p in outs else p for p in ports)
    lines.extend(["X0 %s vdd 0 %s" % (nets, name),
                  ".tran 1n %.3g" % (period * 1.1), ".control", "set num_threads=1", "run",
                  "wrdata %%WAVEFORM%% i(VSENSE) v(%s)" % pin,
                  "quit", ".endc", ".end"])
    return "\n".join(lines) + "\n"


def integrate_charge(path):
    """Trapezoid integral of column 1 (the sense current) over column 0 (time)."""
    rows = []
    for line in path.read_text().splitlines():
        parts = line.split()
        if len(parts) >= 2:
            rows.append((float(parts[0]), float(parts[1])))
    if len(rows) < 2:
        return None
    charge = 0.0
    for (t0, i0), (t1, i1) in zip(rows, rows[1:]):
        charge += 0.5 * (i0 + i1) * (t1 - t0)
    return charge


def _sensitizing_groups(cell, toggling):
    others = [pin for pin in cell["inputs"] if pin != toggling]
    candidates = []
    for bits in itertools.product((0, 1), repeat=len(others)):
        condition = dict(zip(others, bits))
        values = dict(condition)
        values[toggling] = 0
        low = {out: _eval_expression(expr, values)
               for out, expr in cell["functions"].items()}
        values[toggling] = 1
        high = {out: _eval_expression(expr, values)
                for out, expr in cell["functions"].items()}
        active = [out for out in cell["outputs"]
                  if out in low and out in high and low[out] != high[out]
                  and low[out] != "x" and high[out] != "x"]
        candidates.append((condition, active))
    groups = {}
    for output in cell["outputs"]:
        choices = [(condition, active) for condition, active in candidates
                   if output in active]
        if not choices:
            continue
        condition, active = min(
            choices, key=lambda item: (-len(item[1]),
                                       tuple(item[0][pin] for pin in others)))
        key = tuple((pin, condition[pin]) for pin in others)
        groups.setdefault(key, (condition, []))[1].append(output)
    return [{"condition": condition, "outputs": outputs}
            for condition, outputs in groups.values()]


def build_deck(name, cell, toggling, slew, condition, out_pins, period=6e-9):
    """Build a delay deck with an explicit truth-table-sensitizing input vector."""
    ports = [p for p in cell["ports"] if p not in ("VDD", "VSS")]
    lines = ["* %s characterisation, toggling input %s, slew %.3g s"
             % (name, toggling, slew),
             ".lib %s MOS" % MODEL,
             ".include %s" % (LIB / "cdl" / (LIBRARY + ".cdl")),
             ".temp %g" % TEMPERATURE_C,
             ".param supply=%g" % SUPPLY,
             "VDD vdd 0 {supply}",
             "V%s %s 0 PULSE(0 {supply} 1n %.6g %.6g %.6g %.6g)"
             % (toggling, toggling, slew, slew, period / 2, period)]
    for port in cell["inputs"]:
        if port == toggling:
            continue
        if port not in condition:
            raise ValueError("missing sensitization level for %s.%s" % (name, port))
        level = "{supply}" if condition[port] else "0"
        lines.append("V%s %s 0 DC %s" % (port, port, level))
    for index, load in enumerate(LOADS_F):
        nets = " ".join("%s_%d" % (p, index) if p in out_pins else p for p in ports)
        lines.append("X%d %s vdd 0 %s" % (index, nets, name))
        for port in out_pins:
            lines.append("C%s_%d %s_%d 0 %gf" % (port, index, port, index, load))
    stop = 4 * period
    lines.extend([".tran 5p %.3g" % stop])
    nets = ["v(%s)" % toggling]
    for index in range(len(LOADS_F)):
        for port in out_pins:
            nets.append("v(%s_%d)" % (port, index))
    lines.extend([".control", "set num_threads=1", "run",
                  "wrdata %WAVEFORM% " + " ".join(nets), "quit", ".endc", ".end"])
    return "\n".join(lines) + "\n"


def read_waveform(path):
    columns = {}
    rows = []
    for line in path.read_text().splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        rows.append([float(v) for v in parts])
    if not rows:
        return columns
    width = len(rows[0]) // 2
    for index in range(width):
        columns[index] = [(row[2 * index], row[2 * index + 1]) for row in rows]
    return columns




def analyse(columns, cell, toggling, out_pins, condition=None):
    """Return cell/input/output/kind/load/slew/value records from waveform edges.

    Combinational records also carry input_edge and the static sensitizing
    condition. `kind` is derived from the measured output polarity.
    """
    if not columns or 0 not in columns:
        return []
    metadata = cell if isinstance(cell, dict) else {}
    cell_name = metadata.get("name", cell)
    source_edges = _crossings(columns[0], SUPPLY / 2)
    first_edges = []
    seen = set()
    for edge, rising in source_edges:
        if rising not in seen:
            first_edges.append((edge, rising))
            seen.add(rising)
    expected = _expected_polarities(metadata, toggling, condition or {}) if metadata else {}
    results = []
    column = 1
    for load in LOADS_F:
        for port in out_pins:
            if column not in columns:
                return _deduplicate_points(results)
            trace = columns[column]
            column += 1
            output_edges = _crossings(trace, SUPPLY / 2)
            for edge, input_rising in first_edges:
                next_input_edge = next((time for time, _ in source_edges if time > edge), None)
                if next_input_edge is None:
                    continue
                input_direction = "rising" if input_rising else "falling"
                output_direction = expected.get(port, {}).get(input_direction)
                events = [(time, rising) for time, rising in output_edges
                          if edge <= time < next_input_edge
                          and (output_direction is None
                               or rising == (output_direction == "rising"))]
                if not events:
                    continue
                target, output_rising = min(events, key=lambda event: event[0])
                base = {"cell": cell_name, "input": toggling, "output": port,
                        "input_edge": input_direction, "load_f": load,
                        "slew_s": None, "condition": dict(condition or {})}
                results.append(dict(base,
                                    kind="drise" if output_rising else "dfall",
                                    value=target - edge))
                transition = _transition_time(trace, target, output_rising)
                if transition is not None:
                    results.append(dict(base,
                                        kind="trans_rise" if output_rising
                                        else "trans_fall",
                                        value=transition))
    return _deduplicate_points(results)


def _run_spice(deck, wave, log_path):
    completed = subprocess.run(["ngspice", "-b", str(deck)], text=True, env=_SPICE_ENV,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log_path.write_text(completed.stdout)
    if completed.returncode or not wave.is_file() or wave.stat().st_size == 0:
        raise RuntimeError("ngspice failed for %s (rc=%d); see %s" %
                           (deck.name, completed.returncode, log_path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cells", default="")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--jobs", type=int, default=4,
                        help="number of ngspice runs in parallel")
    parser.add_argument("--mode", choices=("delay", "cin", "seq"), default="delay")
    args = parser.parse_args()

    cdl = (LIB / "cdl" / (LIBRARY + ".cdl")).read_text()
    manifest = json.loads((LIB / "manifest.json").read_text())
    cells = parse_cdl(cdl, manifest)
    wanted = [c.strip() for c in args.cells.split(",") if c.strip()] or sorted(cells)
    wanted = [c for c in wanted if c in cells]
    if args.limit:
        wanted = wanted[:args.limit]

    work = args.output / "decks"
    work.mkdir(parents=True, exist_ok=True)
    raw = args.output / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    if args.mode == "seq":
        seq_tasks = []
        for name in wanted:
            cell = cells[name]
            clock = sequential_clock(cell)
            if clock is None:
                continue
            outs = cell["outputs"]
            deck = work / ("seq_%s.sp" % name)
            wave = raw / (deck.stem + ".dat")
            deck.write_text(build_seq_deck(name, cell, clock, outs)
                            .replace("%WAVEFORM%", str(wave)))
            seq_tasks.append((name, clock, outs, deck, wave))

        def run_seq(task):
            name, clock, outs, deck, wave = task
            log_path = raw / (deck.stem + ".log")
            if not (wave.is_file() and log_path.is_file()):
                _run_spice(deck, wave, log_path)
            return name, analyse_seq(read_waveform(wave), name, clock, outs)

        seq_out = args.output / "sequential.json"
        points = _deduplicate_points(
            json.loads(seq_out.read_text()).get("points", [])) if seq_out.is_file() else []
        with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
            for name, found in pool.map(run_seq, seq_tasks):
                points = _merge_points(points, found)
                print("%s: %d clock-to-output points" % (name, len(found)))
                seq_out.write_text(json.dumps({"supply_v": SUPPLY, "temperature_c": TEMPERATURE_C,
                                               "points": points}, indent=1))
        print("wrote %s" % seq_out)
        return

    if args.mode == "cin":
        cin_tasks = []
        for name in wanted:
            cell = cells[name]
            for pin in cell["inputs"]:
                deck = work / ("cin_%s_%s.sp" % (name, pin))
                wave = raw / (deck.stem + ".dat")
                deck.write_text(build_cin_deck(name, cell, pin)
                                .replace("%WAVEFORM%", str(wave)))
                cin_tasks.append((name, pin, deck, wave))

        def run_cin(task):
            name, pin, deck, wave = task
            log_path = raw / (deck.stem + ".log")
            if not (wave.is_file() and log_path.is_file()):
                _run_spice(deck, wave, log_path)
            return name, pin, integrate_charge(wave)

        cin_out = args.output / "cin.json"
        caps = json.loads(cin_out.read_text()) if cin_out.is_file() else {}
        with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
            for name, pin, charge in pool.map(run_cin, cin_tasks):
                if charge is not None:
                    caps.setdefault(name, {})[pin] = charge / SUPPLY
                print("%s %s: %s" % (name, pin,
                                     "n/a" if charge is None else
                                     "%.3f fF" % (charge / SUPPLY * 1e15)))
                cin_out.write_text(json.dumps(caps, indent=1))
        print("wrote %s" % cin_out)
        return

    tasks = []
    for name in wanted:
        cell = cells[name]
        if is_sequential(cell):
            print("skip sequential %s" % name)
            continue
        outs = cell["outputs"]
        if not outs:
            print("skip %s (no output in manifest)" % name)
            continue
        for toggling in cell["inputs"]:
            groups = _sensitizing_groups(cell, toggling)
            if not groups:
                print("skip %s.%s (no manifest sensitization)" % (name, toggling))
                continue
            for group in groups:
                condition = group["condition"]
                group_outs = group["outputs"]
                condition_id = "_".join("%s%d" % item for item in condition.items()) or "only"
                for slew in SLEWS_S:
                    stem = "%s_%s_%s_%.0fp" % (
                        name, toggling, condition_id, slew * 1e12)
                    deck = work / (stem + ".sp")
                    wave = raw / (deck.stem + ".dat")
                    deck.write_text(build_deck(name, cell, toggling, slew,
                                               condition, group_outs)
                                    .replace("%WAVEFORM%", str(wave)))
                    tasks.append((name, toggling, slew, cell, condition,
                                  group_outs, deck, wave))

    def run_one(task):
        name, toggling, slew, cell, condition, outs, deck, wave = task
        log_path = raw / (deck.stem + ".log")
        if not (wave.is_file() and log_path.is_file()):
            _run_spice(deck, wave, log_path)
        points = analyse(read_waveform(wave), cell, toggling, outs, condition)
        for item in points:
            item["slew_s"] = slew
        return name, toggling, slew, points

    out = args.output / "characterization.json"
    records = _deduplicate_points(
        json.loads(out.read_text()).get("points", [])) if out.is_file() else []

    def flush():
        out.write_text(json.dumps({"supply_v": SUPPLY, "temperature_c": TEMPERATURE_C,
                                   "loads_f": LOADS_F, "slews_s": SLEWS_S,
                                   "points": records}, indent=1))

    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        for name, toggling, slew, points in pool.map(run_one, tasks):
            records = _merge_points(records, points)
            print("%s %s slew=%.0fps: %d points"
                  % (name, toggling, slew * 1e12, len(points)))
            flush()
    flush()
    print("wrote %s (%d points)" % (out, len(records)))


if __name__ == "__main__":
    raise SystemExit(main())
