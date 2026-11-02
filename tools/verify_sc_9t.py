#!/usr/bin/env python3
"""Exercise generated 9T geometry, independent extraction and transistor behavior.

Run in ssh suzhou's librelane nix-shell. Reports are evidence, not vendor
signoff. Magic PEX here includes capacitance/coupling, not distributed R.
"""
from __future__ import annotations
import argparse
import bisect
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
try:
    import klayout.db as db
except ImportError:
    import pya as db
import char_spice
from sc9t_geometry import HEIGHT, LAYERS
from verify_netgen import run_netgen_lvs

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = "ETRI050_gen_sc_9t"
MODEL = ROOT / "libs.tech/models/05cmos_model_260210.lib"
_SPICE_ENV = {**os.environ, "OMP_NUM_THREADS": "1"}

FUNCTIONS = {
    "INVX1": lambda a: not a["A"],
    "INVX2": lambda a: not a["A"],
    "INVX4": lambda a: not a["A"],
    "INVX8": lambda a: not a["A"],
    "NAND2X1": lambda a: not (a["A"] and a["B"]),
    "NOR2X1": lambda a: not (a["A"] or a["B"]),
    "NAND3X1": lambda a: not (a["A"] and a["B"] and a["C"]),
    "BUFX2": lambda a: a["A"],
    "TIEHIX1": lambda a: 1,
    "TIELOX1": lambda a: 0,
    "BUFX4": lambda a: a["A"],
    "AND2X1": lambda a: a["A"] and a["B"],
    "OR2X1": lambda a: a["A"] or a["B"],
    "CLKBUFX1": lambda a: a["A"],
    "CLKBUFX2": lambda a: a["A"],
    "CLKBUFX4": lambda a: a["A"],
    "AOI21X1": lambda a: not ((a["A"] and a["B"]) or a["C"]),
    "OAI21X1": lambda a: not ((a["A"] or a["B"]) and a["C"]),
    "NOR3X1": lambda a: not (a["A"] or a["B"] or a["C"]),
    "AOI22X1": lambda a: not ((a["A"] and a["B"]) or (a["C"] and a["D"])),
    "OAI22X1": lambda a: not ((a["A"] or a["B"]) and (a["C"] or a["D"])),
    "XOR2X1": lambda a: a["A"] != a["B"],
    "XNOR2X1": lambda a: a["A"] == a["B"],
    "MUX2X1": lambda a: a["A"] if a["S"] else a["B"],
    "AND2X2": lambda a: a["A"] and a["B"],
    "OR2X2": lambda a: a["A"] or a["B"],
}

# Multi-output cells: pin-level truth, keyed by (cell, output pin).
MULTI_OUTPUT = {
    ("HAX1", "SUM"): lambda a: a["A"] != a["B"],
    ("HAX1", "CO"): lambda a: a["A"] and a["B"],
    ("FAX1", "SUM"): lambda a: (a["A"] ^ a["B"]) ^ a["C"],
    ("FAX1", "CO"): lambda a: (a["A"] and a["B"]) | (a["C"] and (a["A"] ^ a["B"])),
}

# Three-state cells are tested both enabled and disabled. A weak opposing
# bias exposes a switch that leaks or remains connected instead of isolating.
TRISTATE = {
    "TBUFX1": ("EN", "A"),
    "TBUFX2": ("EN", "A"),
    "TGX1": ("EN", "A"),
}
TRISTATE_BIAS_OHM = 100_000.0
TRISTATE_DWELL_NS = 200.0


def execute(command, directory, name):
    directory.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(list(map(str, command)), cwd=directory, text=True,
                            env=_SPICE_ENV if Path(command[0]).name == "ngspice" else None,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = directory / (name + ".log")
    log.write_text(result.stdout)
    return {"command": list(map(str, command)), "returncode": result.returncode,
            "log": str(log), "output": result.stdout}


def drc(gds, top, directory):
    report = directory / "drc.lyrdb"
    result = execute(["klayout", "-b", "-r", ROOT / "libs.tech/klayout/etri_05um_converted_final.drc",
                      "-rd", "gdsfile=" + str(gds), "-rd", "topcell=" + top,
                      "-rd", "resultsfile=" + str(report)], directory, "drc")
    if not report.is_file():
        result.update(passed=False, error="DRC report missing")
        return result
    xml = ET.parse(report).getroot()
    items = xml.findall(".//items/item")
    categories = {}
    for item in items:
        category = item.findtext("category", "unknown")
        categories[category] = categories.get(category, 0) + 1
    result.update(violations=len(items), categories=categories,
                  passed=result["returncode"] == 0 and not items)
    return result


def ant(gds, top, directory):
    report = directory / "ant.lyrdb"
    result = execute(["klayout", "-b", "-r", ROOT / "libs.tech/klayout/etri_05um_ant.drc",
                      "-rd", "gdsfile=" + str(gds), "-rd", "topcell=" + top,
                      "-rd", "resultsfile=" + str(report)], directory, "ant")
    if not report.is_file():
        result.update(passed=False, error="ANT report missing")
        return result
    xml = ET.parse(report).getroot()
    items = xml.findall(".//items/item")
    categories = {}
    for item in items:
        category = item.findtext("category", "unknown")
        categories[category] = categories.get(category, 0) + 1
    result.update(violations=len(items), categories=categories,
                  passed=result["returncode"] == 0 and not items)
    return result


def make_row_matrix(layout, cells, output):
    matrix = layout.create_cell("SC9T_ROW_MATRIX")
    xstep = int((2 * max(cell["width"] for cell in cells) + 20) * 1000)
    for row, (left, right) in enumerate(itertools.product(cells, repeat=2)):
        y = row * 100000
        a, b = layout.cell(left["name"]), layout.cell(right["name"])
        width_a, width_b = round(left["width"] * 1000), round(right["width"] * 1000)
        for column, flipped in enumerate((False, True)):
            x = column * xstep
            matrix.insert(db.CellInstArray(a.cell_index(), db.Trans(x, y)))
            transform = (db.Trans(db.Trans.M90, x + width_a + width_b, y) if flipped
                         else db.Trans(x + width_a, y))
            matrix.insert(db.CellInstArray(b.cell_index(), transform))
        # Adjacent stacked rows share VDD; top row is mirrored about y=27.
        x = 2 * xstep
        matrix.insert(db.CellInstArray(a.cell_index(), db.Trans(x, y)))
        matrix.insert(db.CellInstArray(b.cell_index(), db.Trans(db.Trans.M0, x, y + 54000)))
    layout.write(str(output))
    return {"lateral_pairs": len(cells) ** 2 * 2, "stacked_pairs": len(cells) ** 2}


def physical_view(layout, spec):
    cell = layout.cell(spec["name"])
    height = float(spec.get("height", HEIGHT))
    boundary_index = layout.find_layer(235, 0)
    region = db.Region(cell.begin_shapes_rec(boundary_index))
    expected = db.Region(db.Box(0, 0, round(spec["width"] * 1000), round(height * 1000)))
    errors = []
    if not (region ^ expected).is_empty():
        errors.append("GDS prBoundary differs from declared cell width/height")
    if abs(spec["width"] / 3.2 - round(spec["width"] / 3.2)) > 1e-8:
        errors.append("width is off the3.2um site grid")
    for name, port in spec["pins"].items():
        index = layout.find_layer(LAYERS[port["layer"]], 0)
        metal = db.Region(cell.begin_shapes_rec(index)) if index is not None else db.Region()
        for coords in port["rects"]:
            pin_shape = db.Region(db.Box(*(round(c * 1000) for c in coords)))
            if not (pin_shape - metal).is_empty():
                errors.append("%s LEF pin extends beyond its actual %s metal" % (name, port["layer"]))
    return {"passed": not errors, "errors": errors,
            "width_um": spec["width"], "height_um": height,
            "area_um2": spec["width"] * height, "target_width_um": spec.get("target_width")}


def subcircuit_ports(text, name):
    match = re.search(r"^\.subckt\s+" + re.escape(name) + r"\s+([^\n]+)", text, re.I | re.M)
    if not match:
        raise ValueError("extracted subcircuit missing: " + name)
    return match.group(1).split()


def port_map(text, name):
    """Resolve named SPICE ports or KLayout's numbered, pin-annotated ports."""
    header = re.search(r"^\.subckt\s+" + re.escape(name) + r"\s+([^\n]+)",
                       text, re.I | re.M)
    if not header:
        raise ValueError("extracted subcircuit missing: " + name)
    ports = header.group(1).split()
    pins = re.findall(r"^\* pin (\S+)", text[:header.start()], re.M)
    if len(pins) == len(ports) and all(port.isdigit() for port in ports):
        return dict(zip(pins, ports))
    return {port: port for port in ports}


def interpolate(rows, time, index):
    position = bisect.bisect_left(rows, time, key=lambda row: row[0])
    if position == 0:
        return rows[0][index]
    if position == len(rows):
        return rows[-1][index]
    a, b = rows[position - 1], rows[position]
    return a[index] + (b[index] - a[index]) * (time - a[0]) / (b[0] - a[0])


# Stateful cells need a clocked protocol, not a DC truth table. Each entry maps
# cell -> (period_ns, stimulus description) and is exercised by
# sequential_simulation() below. A cell that is in neither this table nor
# FUNCTIONS is a hard failure, not a silent pass: an earlier revision returned
# passed=True for every unmodelled cell, which is why an inverting LATCHX1 and
# three broken DFFs passed the gate for two days.
SEQUENTIAL = {
    "LATCHX1": "transparent write and both stored states held in 00/01/11",
    "LATCHNAND1": "transparent write on EN high, hold on EN low, write again",
    "LATCHSRX1": "transparent write, hold, async set, async reset",
    "DFFPOSX1": "three positive-edge captures and inactive-edge holds",
    "DFFNEGX1": "three negative-edge captures and inactive-edge holds",
    "DFFSRX1": "capture, SR assertion/release in both phases, set priority and release hold",
}


def sequential_protocol(name, input_pins):
    """Clock/level stimulus for a stateful cell, plus the samples it must hit.

    Every signal is stable around each sample for much longer than the 0.02 ns
    transient step, so it cannot straddle a transition and turn a real pass into
    a false failure or a broken cell into a false pass.
    """
    waveforms = {pin: [] for pin in input_pins}
    samples = []

    def pwl(pin, points):
        waveforms[pin] += points

    if name in ("DFFPOSX1", "DFFNEGX1", "DFFSRX1"):
        # DFFPOSX1 and DFFSRX1 are positive-edge cells; only DFFNEGX1 captures
        # on the falling edge. Treating DFFSRX1 as negative-edge sampled Q one
        # phase early, which read as an inverting flop.
        edge_low = name in ("DFFPOSX1", "DFFSRX1")
        bits = [1, 0, 1]
        stop = 0
        for cycle, bit in enumerate(bits):
            start = cycle * 150
            # clock returns to its idle level, then makes one capture edge
            idle, active = (0, 5) if edge_low else (5, 0)
            pwl("CLK", [(start, idle), (start + 60, idle), (start + 61, active),
                        (start + 120, active), (start + 121, idle)])
            # Avoid duplicate PWL times where consecutive data cycles meet.
            data_start = start if cycle == 0 else start + 1
            pwl("D", [(data_start, 5 * bit), (start + 91, 5 * bit),
                      (start + 92, 5 * (1 - bit)), (start + 140, 5 * (1 - bit)),
                      (start + 141, 5 * bit), (start + 150, 5 * bit)])
            samples += [(start + 90, bit, "capture_%d" % cycle),
                        (start + 110, bit, "hold_active_%d" % cycle),
                        (start + 140, bit, "hold_inactive_edge_%d" % cycle)]
            stop = start + 150
        if name == "DFFSRX1":
            # The low-phase block starts after the capture cycles. A single
            # effective positive edge separates it from the high-phase block;
            # neither block contains an effective edge between assertion,
            # release, and its hold sample.
            low_start = stop + 1
            high_start = stop + 371
            # Keep CLK low until the one positive edge between phase blocks;
            # the 1 ns ramp is local to the edge, not the whole idle window.
            pwl("CLK", [(low_start, 0), (stop + 350, 0), (stop + 351, 5),
                        (high_start + 300, 5)])
            pwl("S", [(0, 5)])
            pwl("R", [(0, 5)])
            phase_events = {
                "low": {
                    "D": [(0, 1), (50, 0), (95, 1), (105, 0),
                          (165, 1), (175, 0), (195, 1), (235, 0)],
                    "S": [(0, 1), (60, 0), (80, 1), (110, 0),
                          (150, 1), (180, 0), (200, 1), (240, 0), (280, 1)],
                    "R": [(0, 1), (10, 0), (30, 1), (100, 0), (130, 1),
                          (170, 0), (220, 1), (260, 0), (280, 1)],
                    "samples": [(20, 0, "async_reset_assert"),
                                (40, 0, "reset_release_hold"),
                                (70, 1, "async_set_assert"),
                                (90, 1, "set_release_hold"),
                                (120, 1, "set_priority_both_asserted"),
                                (140, 1, "both_release_R_first"),
                                (160, 1, "both_release_R_then_S"),
                                (190, 1, "both_release_S_first_priority"),
                                (210, 0, "both_release_S_first"),
                                (230, 0, "both_release_S_then_R"),
                                (250, 1, "simultaneous_release_set_assert"),
                                (270, 1, "simultaneous_release_both_asserted"),
                                (290, 1, "simultaneous_release_hold")],
                },
                "high": {
                    "D": [(0, 0), (45, 1), (105, 0), (165, 1),
                          (175, 0), (195, 1), (235, 0)],
                    "S": [(0, 1), (10, 0), (30, 1), (110, 0),
                          (150, 1), (180, 0), (200, 1), (240, 0), (280, 1)],
                    "R": [(0, 1), (50, 0), (70, 1), (100, 0), (130, 1),
                          (170, 0), (220, 1), (260, 0), (280, 1)],
                    "samples": [(20, 1, "async_set_assert"),
                                (40, 1, "set_release_hold"),
                                (60, 0, "async_reset_assert"),
                                (80, 0, "reset_release_hold"),
                                (120, 1, "set_priority_both_asserted"),
                                (140, 1, "both_release_R_first"),
                                (160, 1, "both_release_R_then_S"),
                                (190, 1, "both_release_S_first_priority"),
                                (210, 0, "both_release_S_first"),
                                (230, 0, "both_release_S_then_R"),
                                (250, 1, "simultaneous_release_set_assert"),
                                (270, 1, "simultaneous_release_both_asserted"),
                                (290, 1, "simultaneous_release_hold")],
                },
            }
            # PWL is linear between points; hold each old level through the
            # event time and reach the new rail over one nanosecond.
            for phase, phase_start in (("low", low_start), ("high", high_start)):
                events = phase_events[phase]
                for pin in ("D", "S", "R"):
                    changes = events[pin]
                    previous = changes[0][1]
                    points = [(phase_start + changes[0][0], 5 * previous)]
                    for time, value in changes[1:]:
                        transition = phase_start + time
                        points += [(transition, 5 * previous), (transition + 1, 5 * value)]
                        previous = value
                    pwl(pin, points)
                samples += [(phase_start + time, expected, phase + "_" + label)
                            for time, expected, label in events["samples"]]
            stop = high_start + 300
        return waveforms, samples, stop

    if name in ("LATCHX1", "LATCHNAND1", "LATCHSRX1"):
        # ENB must not enter this dict: its name starts with "EN", so it would
        # get the EN waveform first and then have the complement appended by
        # pwl(), producing a PWL with duplicated, non-monotonic times. ngspice
        # then resolved ENB to the EN pattern, which kept the latch opaque and
        # made every transparent-write sample read the held value.
        transparent = {pin: [(0, 0), (100, 0), (101, 5), (300, 5), (301, 0),
                             (450, 0), (451, 5)]
                       for pin in input_pins
                       if pin.startswith("EN") and pin != "ENB"}
        for pin, points in transparent.items():
            pwl(pin, points)
        if "ENB" in input_pins:
            pwl("ENB", [(0, 5), (100, 5), (101, 0), (300, 0), (301, 5),
                        (450, 5), (451, 0)])
        pwl("D", [(0, 5), (100, 5), (150, 5), (151, 0), (400, 0), (401, 5)])
        samples += [(150, 1, "transparent_1"), (250, 0, "transparent_0"),
                    (350, 0, "hold_0"), (425, 0, "hold_after_data_change"),
                    (480, 1, "transparent_1b")]
        stop = 550
        if name == "LATCHX1":
            # Capture 1, then hold it as D changes through all three disabled
            # enable combinations. Repeat with the stored state changed to 0.
            pwl("EN", [(620, 5), (621, 0), (700, 0), (701, 5),
                       (780, 5), (781, 0), (860, 0), (861, 5)])
            pwl("ENB", [(660, 0), (661, 5), (740, 5), (741, 0),
                        (820, 0), (821, 5)])
            pwl("D", [(622, 5), (623, 0), (782, 0), (783, 5)])
            samples += [(640, 1, "hold_1_EN0_ENB0"),
                        (680, 1, "hold_1_EN0_ENB1"),
                        (720, 1, "hold_1_EN1_ENB1"),
                        (760, 0, "write_0_after_hold_1"),
                        (800, 0, "hold_0_EN0_ENB0"),
                        (840, 0, "hold_0_EN0_ENB1"),
                        (880, 0, "hold_0_EN1_ENB1")]
            stop = 920
        if name == "LATCHSRX1":
            # Close EN, then exercise asynchronous release and both priority
            # outcomes without allowing transparent D to mask a release fault.
            pwl("EN", [(550, 5), (551, 0), (1160, 0)])
            pwl("D", [(500, 5), (501, 0), (640, 0), (641, 5),
                      (750, 5), (751, 0), (890, 0), (891, 5),
                      (1030, 5), (1031, 0)])
            pwl("SB", [(0, 5), (600, 5), (601, 0), (620, 0), (621, 5),
                       (760, 5), (761, 0), (840, 0), (841, 5),
                       (900, 5), (901, 0), (940, 0), (941, 5),
                       (1040, 5), (1041, 0), (1100, 0), (1101, 5)])
            pwl("RB", [(0, 5), (680, 5), (681, 0), (700, 0), (701, 5),
                       (770, 5), (771, 0), (800, 0), (801, 5),
                       (910, 5), (911, 0), (980, 0), (981, 5),
                       (1050, 5), (1051, 0), (1100, 0), (1101, 5)])
            samples += [(610, 1, "async_set_assert_EN0"),
                        (640, 1, "set_release_hold_EN0"),
                        (690, 0, "async_reset_assert_EN0"),
                        (720, 0, "reset_release_hold_EN0"),
                        (780, 1, "both_asserted_set_priority_EN0"),
                        (820, 1, "both_release_R_first_EN0"),
                        (860, 1, "both_release_R_then_S_EN0"),
                        (920, 1, "both_release_S_first_priority_EN0"),
                        (960, 0, "both_release_S_first_EN0"),
                        (1000, 0, "both_release_S_then_R_EN0"),
                        (1080, 1, "simultaneous_release_set_priority_EN0"),
                        (1120, 1, "simultaneous_release_hold_EN0")]
            # Transparent release must resume D instead of retaining the
            # asynchronously forced value.
            pwl("EN", [(1180, 0), (1181, 5)])
            pwl("D", [(1220, 0), (1221, 5), (1290, 5), (1291, 0)])
            pwl("RB", [(1240, 5), (1241, 0), (1260, 0), (1261, 5)])
            pwl("SB", [(1300, 5), (1301, 0), (1320, 0), (1321, 5)])
            samples += [(1200, 0, "enable_resumes_data_after_hold"),
                        (1250, 0, "async_reset_assert_EN1"),
                        (1280, 1, "reset_release_resumes_data_EN1"),
                        (1310, 1, "async_set_assert_EN1"),
                        (1340, 0, "set_release_resumes_data_EN1")]
            stop = 1360
        return waveforms, samples, stop

    raise KeyError("no sequential protocol for %s" % name)


def functional_simulation(netlist, spec, directory, output_pin=None,
                          model_path=None, model_section="MOS", supply_v=5.0,
                          temperature_c=25.0, load_f=24.17e-15):
    """Simulate public-pin function and validate sampled input rails."""
    model_path = Path(model_path or MODEL).resolve()
    supply_v = float(supply_v)
    temperature_c = float(temperature_c)
    load_f = float(load_f)
    low_rail, high_rail = .04 * supply_v, .96 * supply_v
    voltage_limit = .04 * supply_v
    directory.mkdir(parents=True, exist_ok=True)
    name = spec["name"]
    has_multi = any(cell == name for cell, _ in MULTI_OUTPUT)
    if name not in FUNCTIONS and name not in SEQUENTIAL and not has_multi \
            and name not in TRISTATE:
        # Fill cells and anything else without a logic model. Reported as
        # UNMODELLED rather than passed: an earlier revision returned
        # passed=True here, which let five stateful cells ship unseen.
        return {"passed": False, "function_model": "UNMODELLED",
                "note": "no functional model for this cell; not counted as passing"}
    ports = subcircuit_ports(netlist.read_text(), name)
    if has_multi and output_pin is None:
        outputs = {pin: functional_simulation(
            netlist, spec, directory / pin, output_pin=pin,
            model_path=model_path, model_section=model_section, supply_v=supply_v,
            temperature_c=temperature_c, load_f=load_f)
                   for cell, pin in MULTI_OUTPUT if cell == name}
        return {"passed": all(result["passed"] for result in outputs.values()), "outputs": outputs}
    output_pin = output_pin or ("Q" if name in SEQUENTIAL else "Y")
    input_pins = [pin for pin, info in spec["pins"].items() if info["direction"] == "INPUT"]
    waveforms = {pin: [] for pin in input_pins}
    samples = []
    bias = []
    if name in SEQUENTIAL:
        waveforms, samples, stop = sequential_protocol(name, input_pins)
    else:
        pattern_ns = TRISTATE_DWELL_NS if name in TRISTATE else 20.0
        patterns = list(itertools.product((0, 1), repeat=len(input_pins)))
        if name in TRISTATE and "ENB" in input_pins:
            # EN/ENB are complements of one signal, so half the product space is
            # not a legal input state and must not be scored.
            patterns = [p for p in patterns
                        if dict(zip(input_pins, p))["ENB"] == 1 - dict(zip(input_pins, p))["EN"]]
        # Return to first pattern as an additional transition, not just a DC sweep.
        patterns.append(patterns[0])
        for step, pattern in enumerate(patterns):
            start = step * pattern_ns
            values = dict(zip(input_pins, pattern))
            for pin in input_pins:
                old = waveforms[pin][-1][1] if waveforms[pin] else 5 * values[pin]
                waveforms[pin] += [(start, old), (start + .2, 5 * values[pin])]
            if has_multi:
                fn = MULTI_OUTPUT[(name, output_pin)]
            elif name in TRISTATE:
                enable_pin, _ = TRISTATE[name]
                # A 100 kohm external bias opposite to A establishes whether
                # the disabled switch really isolates its input. Enabled
                # devices must still drive A against that weak load.
                data_pin = TRISTATE[name][1]
                level = 5 * (1 - values[data_pin])
                previous = bias[-1][1] if bias else level
                bias += [(start, previous), (start + .2, level)]
                expected = values[data_pin] if values[enable_pin] else 1 - values[data_pin]
                samples.append((start + pattern_ns - 2.0, expected, values))
                continue
            else:
                fn = FUNCTIONS[name]
            samples.append((start + pattern_ns - 2.0, int(fn(values)), values))
        stop = len(patterns) * pattern_ns
        if name in TRISTATE:
            waveforms["__BIAS"] = bias
    rail_scale = supply_v / 5.0
    for pin, points in waveforms.items():
        waveforms[pin] = [(time, voltage * rail_scale) for time, voltage in points]
    
    deck = ["ETRI050 9T extracted transistor functional smoke",
            '.lib "%s" %s' % (model_path, model_section),
            '.include "%s"' % netlist.resolve(), ".temp %g" % temperature_c]
    # The extractor declares positional ports (`1 2 3 ...`) and records the pin
    # names only in comments, so every stimulus and probe has to be expressed in
    # node names. Using the pin name directly leaves an undefined net and every
    # sample fails, which is what an earlier revision of this gate did.
    mapping = port_map(netlist.read_text(), name)
    output_node = mapping.get(output_pin, output_pin)
    input_nodes = {pin: mapping.get(pin, pin) for pin in input_pins}
    # Preserve output as data column 1; retain each public input trace after it.
    trace_vectors = (["v(%s)" % output_node]
                     + ["v(%s)" % input_nodes[pin] for pin in input_pins])
    # Supplies must drive the same nodes the subcircuit uses for VDD/VSS, which
    # in an extracted netlist are numeric; driving literal VDD/VSS left the cell
    # unpowered and every sample read 1e-67.
    deck.append("V%s %s 0 %.17g" % ("PWR_" + mapping.get("VDD", "VDD"),
                                    mapping.get("VDD", "VDD"), supply_v))
    deck.append("V%s %s 0 0" % ("GND_" + mapping.get("VSS", "VSS"),
                                mapping.get("VSS", "VSS")))
    for pin, points in waveforms.items():
        net = mapping.get(pin, pin)
        deck.append("V%s %s 0 PWL(%s)" % (
            net, net, " ".join("%.17gn %.17g" % p for p in points)))
    if name in TRISTATE:
        deck.append("RBIAS %s __BIAS %.17g" % (output_node, TRISTATE_BIAS_OHM))
    deck.append("XDUT " + " ".join(str(p) for p in ports) + " " + name)
    if load_f > 0.0:
        deck.append("CLOAD %s 0 %.17g" % (output_node, load_f))
    deck += [".tran 0.02n %gn 0 0.02n" % stop, ".control",
             "set num_threads=1", "set numdgt=17",
             "set wr_singlescale", "set wr_vecnames", "run",
             "wrdata waveform.dat " + " ".join(trace_vectors),
             "quit", ".endc", ".end"]
    circuit = directory / "functional.cir"
    circuit.write_text("\n".join(deck) + "\n")
    result = execute(["ngspice", "-b", circuit], directory, "ngspice")
    waveform = directory / "waveform.dat"
    if result["returncode"] or not waveform.is_file():
        result.update(passed=False, error="transient did not produce waveform")
        return result
    rows = [[float(value) for value in line.split()] for line in waveform.read_text().splitlines()[1:] if line.strip()]
    observations = []
    for ns, expected, stimulus in samples:
        time_s = ns * 1e-9
        observed = interpolate(rows, time_s, 1)
        passed = observed >= high_rail if expected else observed <= low_rail
        # Bound both states too: a divergent voltage is not a valid logic level.
        passed = passed and -voltage_limit <= observed <= supply_v + voltage_limit
        input_levels = {}
        for index, pin in enumerate(input_pins, 2):
            intended_voltage = interpolate(waveforms[pin], ns, 1)
            intended_level = (0 if -voltage_limit <= intended_voltage <= low_rail else
                              1 if high_rail <= intended_voltage <= supply_v + voltage_limit else None)
            input_voltage = interpolate(rows, time_s, index)
            input_level = (0 if -voltage_limit <= input_voltage <= low_rail else
                           1 if high_rail <= input_voltage <= supply_v + voltage_limit else None)
            input_ok = intended_level is not None and input_level == intended_level
            input_levels[pin] = {"expected": intended_level,
                                 "planned_voltage": intended_voltage,
                                 "observed": input_level,
                                 "observed_voltage": input_voltage,
                                 "passed": input_ok}
        inputs_passed = all(level["passed"] for level in input_levels.values())
        observations.append({"time_ns": ns, "expected": expected, "voltage": observed,
                             "stimulus": stimulus, "inputs": input_levels,
                             "inputs_passed": inputs_passed,
                             "passed": passed and inputs_passed})
    result.update(passed=all(row["passed"] for row in observations), samples=observations,
                  load_f=load_f, voltage_v=supply_v, temperature_c=temperature_c,
                  model_path=str(model_path), model_section=model_section,
                  waveform=str(waveform), waveform_pins=[output_pin] + input_pins,
                  tristate_protocol=(
                      {"bias_resistance_ohm": TRISTATE_BIAS_OHM,
                       "pattern_duration_ns": TRISTATE_DWELL_NS,
                       "input_transition_ns": .2,
                       "sample_offset_ns": TRISTATE_DWELL_NS - 2.0,
                       "scope": "settled isolation/drive against opposite-data weak bias; not a speed limit"}
                      if name in TRISTATE else None))
    return result


def _map_timing_instance_ports(deck, cell, netlist_ports):
    """Bind a generated timing deck to the actual SPICE subcircuit port order."""
    ports = list(cell["ports"])
    if len({port.casefold() for port in ports}) != len(ports):
        raise ValueError("candidate CDL repeats a formal timing port")
    supplies = {port.casefold(): port for port in ports
                if port.casefold() in {"vdd", "vss"}}
    if set(supplies) != {"vdd", "vss"}:
        raise ValueError("candidate CDL must expose VDD and VSS timing ports")
    generated_order = [port for port in ports if port.casefold() not in {"vdd", "vss"}]
    generated_order += [supplies["vdd"], supplies["vss"]]
    if len({port.casefold() for port in netlist_ports}) != len(netlist_ports):
        raise ValueError("extracted timing netlist repeats a formal port")
    if {port.casefold() for port in generated_order} != {
            port.casefold() for port in netlist_ports}:
        raise ValueError("candidate CDL and extracted timing netlist expose different ports")

    lines = deck.splitlines()
    mapped_instances = 0
    for index, line in enumerate(lines):
        fields = line.split()
        if (not fields or fields[0][0].casefold() != "x" or
                fields[-1].casefold() != cell["name"].casefold()):
            continue
        nodes = fields[1:-1]
        if len(nodes) != len(generated_order):
            raise ValueError("generated timing instance has the wrong number of candidate CDL ports")
        by_port = {port.casefold(): node for port, node in zip(generated_order, nodes)}
        fields[1:-1] = [by_port[port.casefold()] for port in netlist_ports]
        lines[index] = " ".join(fields)
        mapped_instances += 1
    if not mapped_instances:
        raise ValueError("generated timing deck contains no instance of %s" % cell["name"])
    return "\n".join(lines) + "\n"


def _analyse_sequential_timing_after_seed(columns, cell, clock, outputs):
    """Measure only transitions after a known first capture establishes state."""
    if not columns or 0 not in columns:
        return [], []
    clock_trace = columns[0]
    clock_edges = char_spice._crossings(clock_trace, char_spice.SUPPLY / 2)
    active_rising = char_spice._clock_edge(cell["name"], clock) == "rising"
    active_edges = [time for time, rising in clock_edges if rising == active_rising]
    clock_starts = (
        char_spice._crossings(clock_trace, 0.1 * char_spice.SUPPLY, True) +
        char_spice._crossings(clock_trace, 0.9 * char_spice.SUPPLY, False))
    clock_starts.sort()
    active_starts = [time for time, rising in clock_starts if rising == active_rising]
    if len(active_edges) < 2 or len(active_edges) != len(active_starts):
        return [], [{"input": clock, "error": "no aligned post-initialization active edge"}]

    windows = []
    for start, edge in zip(active_starts[1:], active_edges[1:]):
        # The final active phase ends at the observed stop even when its next
        # inactive clock edge lies beyond the waveform.
        stop = next((time for time, _rising in clock_starts if time > edge),
                    clock_trace[-1][0])
        if stop > edge:
            windows.append((start, edge, stop))
    if not windows:
        return [], [{"input": clock, "error": "no complete post-initialization active-edge window"}]

    records, issues = [], []
    column = 1
    for load in char_spice.LOADS_F:
        for output in outputs:
            if column not in columns:
                return records, issues + [{"input": clock, "error": "incomplete output waveform"}]
            trace = columns[column]
            column += 1
            crossings = char_spice._crossings(trace, char_spice.SUPPLY / 2)
            for start, edge, stop in windows:
                events = [(time, rising) for time, rising in crossings
                          if start <= time < stop]
                if len(events) > 1:
                    issues.append({"input": clock, "output": output, "load_f": load,
                                   "edge_ns": edge * 1e9,
                                   "error": "multiple output transitions in one active-edge window"})
                    continue
                if not events:
                    continue
                target, rising = events[0]
                delay = target - edge
                base = {"cell": cell["name"], "input": clock, "output": output,
                        "timing_type": "rising_edge" if active_rising else "falling_edge",
                        "load_f": load, "slew_s": None}
                records.append(dict(base, kind="drise" if rising else "dfall", value=delay))
                transition = char_spice._transition_time(trace, target, rising)
                if transition is None:
                    issues.append({"input": clock, "output": output, "load_f": load,
                                   "edge_ns": edge * 1e9,
                                   "error": "output transition time could not be measured"})
                else:
                    records.append(dict(base,
                                        kind="trans_rise" if rising else "trans_fall",
                                        value=transition))
                if delay < 0:
                    issues.append({"input": clock, "output": output, "load_f": load,
                                   "edge_ns": edge * 1e9, "delay_s": delay,
                                   "error": "output transition precedes its causal active edge"})

            first_measured_start = windows[0][0]
            for time, _rising in crossings:
                if time >= first_measured_start and not any(
                        start <= time < stop for start, _edge, stop in windows):
                    issues.append({"input": clock, "output": output, "load_f": load,
                                   "time_ns": time * 1e9,
                                   "error": "output transition occurred outside an active-edge window"})
    return char_spice._deduplicate_points(records), issues


def _tristate_control_timing(netlist, cell, directory, model_path, netlist_ports):
    """Measure enable/disable with an explicit opposing output bias."""
    name = cell["name"]
    enable, data = TRISTATE[name]
    output = cell["outputs"][0]
    ports = [port for port in cell["ports"] if port not in ("VDD", "VSS")]
    model_path = Path(model_path or MODEL).resolve()
    period_ns = 2.0 * TRISTATE_DWELL_NS
    records, runs, missing = [], [], []
    for bit in (0, 1):
        work = directory / ("data_%d" % bit)
        work.mkdir(parents=True, exist_ok=True)
        wave = work / "timing.dat"
        lines = ["* %s biased three-state enable/disable, data=%d" % (name, bit),
                 '.lib "%s" MOS' % model_path,
                 '.include "%s"' % netlist, ".temp 25", "VDD vdd 0 5",
                 "V%s %s 0 PULSE(0 5 10n .2n .2n %gn %gn)" %
                 (enable, enable, TRISTATE_DWELL_NS, period_ns),
                 "V%s %s 0 %d" % (data, data, 5 * bit),
                 "VBIAS __BIAS 0 %d" % (5 * (1 - bit))]
        if "ENB" in cell["inputs"]:
            lines.append("BENB ENB 0 V=5-v(%s)" % enable)
        for index, load in enumerate(char_spice.LOADS_F):
            output_node = "%s_%d" % (output, index)
            nodes = [output_node if port == output else port for port in ports]
            lines += ["X%d %s vdd 0 %s" % (index, " ".join(nodes), name),
                      "CLOAD%d %s 0 %gf" % (index, output_node, load),
                      "RBIAS%d %s __BIAS %.17g" %
                      (index, output_node, TRISTATE_BIAS_OHM)]
        lines += [".tran 5p %gn 0 5p" % (2.0 * period_ns), ".control",
                  "set num_threads=1", "set numdgt=17", "run",
                  "wrdata %s v(%s) %s" %
                  (wave.resolve(), enable, " ".join(
                      "v(%s_%d)" % (output, index)
                      for index in range(len(char_spice.LOADS_F)))),
                  "quit", ".endc", ".end"]
        circuit = work / "timing.sp"
        circuit.write_text(_map_timing_instance_ports(
            "\n".join(lines) + "\n", cell, netlist_ports))
        run = execute(["ngspice", "-b", circuit], work, "ngspice")
        runs.append({"input": enable, "condition": {data: bit},
                     "paired_control": "ENB" if "ENB" in cell["inputs"] else None,
                     "log": run["log"], "returncode": run["returncode"]})
        if run["returncode"] != 0 or not wave.is_file():
            missing.append({"input": enable, "condition": {data: bit},
                            "error": "biased enable/disable transient failed"})
            continue
        points = char_spice.analyse(
            char_spice.read_waveform(wave), name, enable, [output], {data: bit})
        for point in points:
            point["timing_type"] = ("three_state_enable" if point["input_edge"] == "rising"
                                    else "three_state_disable")
            point["bias_resistance_ohm"] = TRISTATE_BIAS_OHM
        records.extend(points)
        for load in char_spice.LOADS_F:
            for enabled in (True, False):
                timing_type = "three_state_enable" if enabled else "three_state_disable"
                rising = bool(bit) if enabled else not bit
                required = {"drise", "trans_rise"} if rising else {"dfall", "trans_fall"}
                measured = [point for point in points
                            if point["load_f"] == load and
                            point["timing_type"] == timing_type]
                observed = {point["kind"] for point in measured
                            if math.isfinite(point["value"]) and point["value"] >= 0.0}
                if not required <= observed:
                    missing.append({"input": enable, "condition": {data: bit},
                                    "output": output, "load_f": load,
                                    "timing_type": timing_type,
                                    "required": sorted(required), "observed": sorted(observed)})
    return {"arcs": records, "runs": runs, "unmeasured": missing,
            "bias_resistance_ohm": TRISTATE_BIAS_OHM,
            "state_dwell_ns": TRISTATE_DWELL_NS,
            "scope": "bias-dependent enable/disable diagnostic, not intrinsic or formal Liberty"}


def timing_arcs(netlist, spec, directory, model_path=None):
    """Sensitized single-PVT arcs using char_spice facilities, not Liberty."""
    netlist = Path(netlist).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    name = spec["name"]
    inputs = [pin for pin, info in spec.get("pins", {}).items()
              if info["direction"] == "INPUT"]
    if not inputs:
        if name in {"TIEHIX1", "TIELOX1"}:
            return {"status": "NOT_APPLICABLE", "passed": True, "arcs": {},
                    "reason": "constant tie has no input pin and therefore no input timing arc"}
        return {"status": "NOT_CHARACTERIZED", "passed": False, "arcs": {},
                "reason": "no input pin is available for sensitized timing"}
    cdl = spec.get("cdl")
    if not cdl:
        return {"status": "NOT_CHARACTERIZED", "passed": False, "arcs": {},
                "reason": "manifest CDL is unavailable for char_spice port ordering"}
    cell = char_spice.parse_cdl(cdl, {"cells": [spec]}).get(name)
    if cell is None:
        return {"status": "NOT_CHARACTERIZED", "passed": False, "arcs": {},
                "reason": "char_spice could not parse the candidate CDL"}
    try:
        netlist_ports = subcircuit_ports(netlist.read_text(encoding="utf-8"), name)
    except (OSError, ValueError) as error:
        return {"status": "NOT_CHARACTERIZED", "passed": False, "arcs": [],
                "reason": "cannot read extracted timing port order: %s" % error}
    if char_spice.sequential_clock(cell):
        tasks = [("sequential", None, None, cell["outputs"])]
    else:
        tasks = [(pin, group["condition"], index, group["outputs"])
                 for pin in inputs if name not in TRISTATE or pin == TRISTATE[name][1]
                 for index, group in enumerate(char_spice._sensitizing_groups(cell, pin))]
    if not tasks:
        return {"status": "NOT_CHARACTERIZED", "passed": False, "arcs": {},
                "reason": "no sensitizable input-to-output path was found"}

    def candidate_deck(text):
        rows = []
        for line in text.splitlines():
            if line.lower().startswith(".lib "):
                rows.append('.lib "%s" MOS' % model_path)
            elif line.lower().startswith(".include "):
                rows.append('.include "%s"' % netlist)
            else:
                rows.append(line)
        return _map_timing_instance_ports("\n".join(rows) + "\n", cell, netlist_ports)

    records, runs, missing = [], [], []
    if char_spice.sequential_clock(cell):
        clock = char_spice.sequential_clock(cell)
        deck = char_spice.build_seq_deck(name, cell, clock, cell["outputs"],
                                         slew=.2e-9, period=4e-9)
        wave = directory / "sequential.dat"
        circuit = directory / "sequential.sp"
        try:
            circuit.write_text(candidate_deck(deck).replace(
                "%WAVEFORM%", str(wave.resolve())))
        except ValueError as error:
            return {"status": "NOT_CHARACTERIZED", "passed": False, "arcs": [],
                    "reason": "cannot map timing deck to extracted ports: %s" % error}
        run = execute(["ngspice", "-b", circuit], directory / "sequential", "ngspice")
        runs.append({"input": clock, "log": run["log"],
                     "returncode": run["returncode"]})
        if run["returncode"] == 0 and wave.is_file():
            columns = char_spice.read_waveform(wave)
            points, issues = _analyse_sequential_timing_after_seed(
                columns, cell, clock, cell["outputs"])
            records.extend(points)
            missing.extend(issues)
            for output in cell["outputs"]:
                for load in char_spice.LOADS_F:
                    kinds = {point["kind"] for point in points
                             if point["output"] == output and point["load_f"] == load}
                    if not {"drise", "dfall"} <= kinds:
                        missing.append({"input": clock, "output": output,
                                        "load_f": load, "required": ["drise", "dfall"],
                                        "observed": sorted(kinds)})
        else:
            missing.append({"input": clock, "error": "clock-to-output transient failed"})
    else:
        for toggling, condition, group_index, outputs in tasks:
            stem = "%s_%02d" % (toggling, group_index)
            work = directory / stem
            work.mkdir(parents=True, exist_ok=True)
            deck = char_spice.build_deck(name, cell, toggling, .2e-9,
                                         condition, outputs)
            wave = work / "timing.dat"
            circuit = work / "timing.sp"
            try:
                circuit.write_text(candidate_deck(deck).replace(
                    "%WAVEFORM%", str(wave.resolve())))
            except ValueError as error:
                missing.append({"input": toggling, "condition": condition,
                                "error": "cannot map timing deck to extracted ports: %s" % error})
                continue
            run = execute(["ngspice", "-b", circuit], work, "ngspice")
            runs.append({"input": toggling, "condition": condition,
                         "outputs": outputs, "log": run["log"],
                         "returncode": run["returncode"]})
            if run["returncode"] != 0 or not wave.is_file():
                missing.append({"input": toggling, "condition": condition,
                                "error": "sensitized input-to-output transient failed"})
                continue
            points = char_spice.analyse(char_spice.read_waveform(wave), cell,
                                        toggling, outputs, condition)
            records.extend(points)
            expected = char_spice._expected_polarities(cell, toggling, condition)
            for output in outputs:
                for load in char_spice.LOADS_F:
                    observed = {point["kind"] for point in points
                                if point["output"] == output and point["load_f"] == load}
                    polarities = expected.get(output)
                    required = ({"drise" if direction == "rising" else "dfall"
                                 for direction in polarities.values()}
                                if polarities else observed)
                    if not required or not required <= observed:
                        missing.append({"input": toggling, "condition": condition,
                                        "output": output, "load_f": load,
                                        "required": sorted(required),
                                        "observed": sorted(observed)})
    tristate_control = None
    if name in TRISTATE:
        tristate_control = _tristate_control_timing(
            netlist, cell, directory / "tristate_control", model_path, netlist_ports)
        records.extend(tristate_control["arcs"])
        runs.extend(tristate_control["runs"])
        missing.extend(tristate_control["unmeasured"])
    return {"status": "MEASURED", "passed": not missing, "arcs": records,
            "runs": runs, "unmeasured": missing, "loads_f": list(char_spice.LOADS_F),
            "input_transition_ns": .2, "voltage_v": 5, "temperature_c": 25,
            "evidence": "sensitized ngspice measurements; not formalLiberty",
            "units": {"load_f": "fF", "loads_f": "fF", "value": "s", "slew_s": "s"},
            "pex_port_order": netlist_ports,
            "tristate_control": tristate_control,
            "sequential_initialization": {
                "method": "first active edge writes known D; that edge is excluded from timing",
                "async_controls_tied_inactive": {
                    pin: "VDD" for pin in cell["inputs"]
                    if pin.casefold() in {"s", "r", "sb", "rb"}},
                "edge_reference": "50%-VDD crossing; output events must follow active-edge start",
            } if char_spice.sequential_clock(cell) else None}


def verilog_smoke(library, specs, directory):
    directory.mkdir(parents=True, exist_ok=True)
    specs = [spec for spec in specs if not spec.get("physical_only")]
    specs_by_name = {spec["name"]: spec for spec in specs}
    modeled_names = (set(FUNCTIONS) | set(TRISTATE) | set(SEQUENTIAL)
                     | {cell for cell, _ in MULTI_OUTPUT})
    missing = modeled_names - set(specs_by_name)
    if missing:
        return {"passed": False, "error": "missing modeled Verilog cells: "
                + ", ".join(sorted(missing))}

    output_pins = {}
    for spec in specs:
        name = spec["name"]
        for pin, info in spec["pins"].items():
            if info["direction"] != "OUTPUT":
                continue
            if (name in FUNCTIONS or name in TRISTATE or name in SEQUENTIAL
                    or (name, pin) in MULTI_OUTPUT):
                output_pins.setdefault(name, []).append(pin)
    input_pins = sorted({pin for spec in specs if spec["name"] in modeled_names
                         for pin, info in spec["pins"].items()
                         if info["direction"] == "INPUT"})
    if any(not output_pins.get(name) for name in modeled_names):
        missing = sorted(name for name in modeled_names if not output_pins.get(name))
        return {"passed": False, "error": "missing modeled output pins: "
                + ", ".join(missing)}

    def output_wire(cell, pin):
        return "out_%s_%s" % (cell, pin)

    lines = ["`timescale 1ns/1ps", "module tb;"]
    lines += ["reg " + pin + ";" for pin in input_pins]
    for spec in specs:
        name = spec["name"]
        if name not in modeled_names:
            continue
        for pin in output_pins.get(name, []):
            wire = output_wire(name, pin)
            lines.append("%s %s;" % ("tri" if name in TRISTATE else "wire", wire))
            if name in TRISTATE:
                bias = "bias_" + name
                lines += ["reg " + bias + ";",
                          "assign (weak0, weak1) %s = %s;" % (wire, bias)]
        connections = []
        for pin, info in spec["pins"].items():
            if pin in ("VDD", "VSS"):
                continue
            target = output_wire(name, pin) if pin in output_pins.get(name, []) else pin
            connections.append(".%s(%s)" % (pin, target))
        lines.append("%s u_%s(%s);" % (name, name, ",".join(connections)))

    lines.append("initial begin")
    lines += [pin + " = 0;" for pin in input_pins]
    lines += ["bias_%s = 0;" % name for name in TRISTATE]
    for spec in specs:
        name = spec["name"]
        if name not in modeled_names:
            continue
        if name in SEQUENTIAL:
            continue
        pins = [pin for pin, info in spec["pins"].items()
                if info["direction"] == "INPUT"]
        if name in TRISTATE:
            enable_pin, data_pin = TRISTATE[name]
            patterns = list(itertools.product((0, 1), repeat=len(pins)))
            if "ENB" in pins:
                patterns = [pattern for pattern in patterns
                            if dict(zip(pins, pattern))["ENB"]
                            == 1 - dict(zip(pins, pattern))["EN"]]
            for pattern in patterns:
                values = dict(zip(pins, pattern))
                lines += ["%s = %d;" % (pin, values[pin]) for pin in pins]
                lines.append("bias_%s = %d;" % (name, 1 - values[data_pin]))
                expected = (values[data_pin] if values[enable_pin]
                            else 1 - values[data_pin])
                lines.append("#1;")
                lines.append("if (%s !== 1'b%d) $fatal(1, \"truth %s.%s\");"
                             % (output_wire(name, output_pins[name][0]),
                                expected, name, output_pins[name][0]))
            continue

        if name in FUNCTIONS:
            functions = {output_pins[name][0]: FUNCTIONS[name]}
        else:
            functions = {pin: function for (cell, pin), function in MULTI_OUTPUT.items()
                         if cell == name}
        for pattern in itertools.product((0, 1), repeat=len(pins)):
            values = dict(zip(pins, pattern))
            lines += ["%s = %d;" % (pin, values[pin]) for pin in pins]
            lines.append("#1;")
            for pin, function in functions.items():
                expected = int(function(values))
                lines.append("if (%s !== 1'b%d) $fatal(1, \"truth %s.%s\");"
                             % (output_wire(name, pin), expected, name, pin))

    for spec in specs:
        name = spec["name"]
        if name not in SEQUENTIAL:
            continue
        pins = [pin for pin, info in spec["pins"].items()
                if info["direction"] == "INPUT"]
        waveforms, samples, stop = sequential_protocol(name, pins)
        for pin in pins:
            points = waveforms[pin]
            if not points:
                return {"passed": False, "error": "no sequential waveform for %s.%s"
                        % (name, pin)}
            lines.append("%s = %d;" % (pin, int(points[0][1] >= 2.5)))

        schedule = {}
        for pin in pins:
            for time, voltage in waveforms[pin][1:]:
                schedule.setdefault(time, {"inputs": [], "samples": []})["inputs"].append(
                    (pin, int(voltage >= 2.5)))
        for time, expected, label in samples:
            schedule.setdefault(time, {"inputs": [], "samples": []})["samples"].append(
                (expected, label))
        previous = 0
        for time in sorted(schedule):
            delay = time - previous
            if delay > 0:
                lines.append("#%s;" % format(delay, ".9g"))
            event = schedule[time]
            lines += ["%s = %d;" % (pin, value) for pin, value in event["inputs"]]
            for expected, label in event["samples"]:
                wire = output_wire(name, output_pins[name][0])
                lines.append("if (%s !== 1'b%d) $fatal(1, \"sequential %s.%s\");"
                             % (wire, expected, name, label))
            previous = time
        if stop > previous:
            lines.append("#%s;" % format(stop - previous, ".9g"))
        lines.append("#1;")
    lines += ['$display("FUNCTIONAL_VIEWS_PASS"); $finish; end', "endmodule"]
    testbench = directory / "tb.v"
    testbench.write_text("\n".join(lines) + "\n")
    binary = directory / "simulation"
    compile_result = execute(["iverilog", "-g2012", "-s", "tb", "-o", binary,
                              library / "verilog" / (LIBRARY + ".v"), testbench], directory, "iverilog")
    if compile_result["returncode"]:
        return {**compile_result, "passed": False}
    run = execute(["vvp", binary], directory, "vvp")
    return {**run, "passed": run["returncode"] == 0
            and "FUNCTIONAL_VIEWS_PASS" in run["output"]}


def read_lef_with_openroad(library, directory):
    directory.mkdir(parents=True, exist_ok=True)
    script = directory / "read_lef.tcl"
    script.write_text("read_lef {%s}\nread_lef {%s}\nwrite_db {%s}\nexit\n" %
                      (library / "lef" / (LIBRARY + "_tech.lef"),
                       library / "lef" / (LIBRARY + ".lef"), directory / "library.odb"))
    result = execute(["openroad", "-exit", script], directory, "openroad")
    result["passed"] = result["returncode"] == 0 and (directory / "library.odb").is_file()
    return result


def verify_cell(library, gds, spec, out, electrical, model_path=None):
    model_path = Path(model_path or MODEL).resolve()
    name = spec["name"]
    directory = out / "cells" / name
    directory.mkdir(parents=True, exist_ok=True)
    # Netgen infers SPICE syntax from the extension and does not recognize CDL.
    # A byte-identical evidence copy is a file-format adapter, not a graph edit.
    reference = directory / "reference.spice"
    reference.write_bytes((library / "cdl" / (LIBRARY + ".cdl")).read_bytes())
    result = {"cell": name, "drc": drc(gds, name, directory / "single")}
    result["ant"] = ant(gds, name, directory / "single")
    if spec.get("physical_only"):
        result["physical_only"] = True
        result["passed"] = result["drc"].get("passed") is True and result["ant"].get("passed") is True
        return result
    extracted = directory / "klayout" / "layout.spice"
    lvs = execute(["klayout", "-b", "-r", ROOT / "libs.tech/klayout/etri_05um.lvs",
                   "-rd", "gdsfile=" + str(gds), "-rd", "topcell=" + name,
                   "-rd", "circuit=" + str(reference),
                   "-rd", "reportfile=" + str(extracted.parent / "lvs.lvsdb"),
                   "-rd", "netlistfile=" + str(extracted)], extracted.parent, "lvs")
    lvs["passed"] = lvs["returncode"] == 0 and "LVS PASSED" in lvs["output"]
    result["klayout_lvs"] = lvs
    if extracted.is_file():
        result["klayout_netgen"] = run_netgen_lvs(extracted, name, reference, name, directory / "numeric-netgen")
    magic_dir = directory / "magic"
    magic = execute([sys.executable, ROOT / "tools/verify_magic_extraction.py", "--gdsfile", gds,
                     "--topcell", name, "--circuit", reference, "--output-dir", magic_dir],
                    directory, "magic_lvs")
    magic_summary = magic_dir / "summary.json"
    magic["passed"] = magic["returncode"] == 0 and magic_summary.is_file() and json.loads(magic_summary.read_text()).get("passed") is True
    result["magic_lvs"] = magic
    if electrical and lvs["passed"] and result.get("klayout_netgen", {}).get("passed"):
        normalized = Path(result["klayout_netgen"]["layout_view"])
        result["extracted_function"] = functional_simulation(
            normalized, spec, directory / "simulation", model_path=model_path)
    if electrical and magic["passed"]:
        pex_dir = directory / "pex"
        pex = execute([ROOT / "libs.tech/magic/run_pex.sh", gds, name, pex_dir], directory, "pex")
        pex_netlist = pex_dir / (name + ".spice")
        pex["passed"] = pex["returncode"] == 0 and pex_netlist.is_file()
        if pex["passed"]:
            pex["capacitors"] = len(re.findall(r"^C\S+\s", pex_netlist.read_text(), re.M))
            pex["function"] = functional_simulation(
                pex_netlist, spec, directory / "pex-simulation", model_path=model_path)
            pex["timing"] = timing_arcs(
                pex_netlist, spec, directory / "timing", model_path=model_path)
            pex["passed"] = (pex["capacitors"] > 0 and pex["function"]["passed"]
                             and pex["timing"].get("passed") is True)
        result["magic_capacitance_pex"] = pex
    required = [result["drc"], result["ant"], lvs, result.get("klayout_netgen", {}), magic]
    if electrical:
        required += [result.get("extracted_function", {}), result.get("magic_capacitance_pex", {})]
    result["passed"] = all(check.get("passed") is True for check in required)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--physical-only", action="store_true")
    args = parser.parse_args()
    library, out = args.library_dir.resolve(), args.output_dir.resolve()
    if out.exists():
        raise ValueError("evidence directory already exists; preserve prior results")
    out.mkdir(parents=True)
    manifest = json.loads((library / "manifest.json").read_text())
    gds = library / "gds" / (LIBRARY + ".gds")
    layout = db.Layout()
    layout.read(str(gds))
    result = {"status": "FAIL", "library": str(library), "execution_host": subprocess.check_output(["hostname"], text=True).strip(),
              "gds_sha256": hashlib.sha256(gds.read_bytes()).hexdigest(),
              "physical_views": {spec["name"]: physical_view(layout, spec) for spec in manifest["cells"]}, "cells": []}
    # The single-height row matrix is intentionally limited to 9T cells.
    # Double-height 18T cells (for example a future DFF) are covered by
    # tools/test_sc9t_mixed_height.py instead of being forced into this matrix.
    row_cells = [spec for spec in manifest["cells"]
                 if abs(float(spec.get("height", HEIGHT)) - HEIGHT) < 1e-9]
    matrix = out / "row_matrix.gds"
    if row_cells:
        result["row_coverage"] = make_row_matrix(layout, row_cells, matrix)
        result["row_drc"] = drc(matrix, "SC9T_ROW_MATRIX", out / "row")
    else:
        result["row_coverage"] = {"status": "NO_SINGLE_HEIGHT_CELLS"}
        result["row_drc"] = {"passed": True}
    result["lef_import"] = read_lef_with_openroad(library, out / "lef-import")
    result["verilog_function"] = verilog_smoke(library, manifest["cells"], out / "verilog")
    for spec in manifest["cells"]:
        try:
            cell = verify_cell(library, gds, spec, out, electrical=not args.physical_only)
        except Exception as error:
            cell = {"cell": spec["name"], "passed": False, "error": "%s: %s" % (type(error).__name__, error)}
        result["cells"].append(cell)
        print(spec["name"], "PASS" if cell["passed"] else "FAIL", flush=True)
        (out / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    if (result["row_drc"]["passed"] and all(view["passed"] for view in result["physical_views"].values())
            and all(cell["passed"] for cell in result["cells"])
            and result["lef_import"]["passed"] and result["verilog_function"]["passed"]):
        result["status"] = "PASS"
    (out / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    print("9T acceptance:", result["status"], out / "summary.json")
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
