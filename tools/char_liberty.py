#!/usr/bin/env python3
"""Emit a RESEARCH-ONLY Liberty view from characterization.json.

This is explicitly not a signoff library. AGENTS.md section 1 forbids using the
ETRI050 study model cards to produce a formal Liberty timing view, so the header
of the generated file says so in three places and the library name carries the
`_research` suffix. It exists so that the P&R experiments and the standard-cell
comparisons have a consistent, reproducible delay estimate that is traceable to
the decks in audit/char_*/decks.

    python3 tools/char_liberty.py --input audit/char_2026-10-25/characterization.json \
        --output libs.ref/ETRI050_gen_sc_9t/lib/ETRI050_gen_sc_9t_research.lib
"""
from __future__ import annotations

import argparse
import itertools
import json
import re
from collections import defaultdict
from pathlib import Path

try:
    from . import char_spice
except ImportError:
    import char_spice

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "libs.ref" / "ETRI050_gen_sc_9t"
LIBRARY = "ETRI050_gen_sc_9t"

HEADER = """/*
 * ============================================================================
 *  RESEARCH-ONLY LIBERTY VIEW - NOT FOR SIGNOFF
 * ============================================================================
 *  Derived from the ETRI050 study model cards (libs.tech/models) with ngspice,
 *  at 5.0 V and 25 C, with three output loads.
 *
 *  AGENTS.md section 1: "严禁使用当前卡生成正式 Liberty (.lib) 时序库".
 *  This file is therefore NOT a formal timing view. It must not be shipped to
 *  a foundry, used for signoff, or quoted as an ETRI guarantee. Every number
 *  here is reproducible from the saved characterization decks and JSON data.
 *
 *  Library   : ETRI050 9T prototype (27 um row)
 *  Corners   : typical only (one model card, no SS/FF or temperature sweep)
 *  Inputs    : vdd 5.0 V, temperature 25 C; combinational inputs are toggled
 *              one at a time with other pins at a sensitizing Boolean vector
 *  Tables    : full-swing input ramps 0.1/0.5 ns, Liberty 10-90% indices
 *              0.08/0.4 ns, three loads; incomplete grids omitted.
 *              Sequential CLK/EN full-swing ramp is fixed at 0.1 ns.
 *  High-Z    : enable/disable arcs without complete loaded measurements remain
 *              unmeasured and are omitted
 *  Sequential: only measured CLK/EN-to-output arcs; no setup/hold or signoff
 *              coverage is characterized or implied
 * ============================================================================
 */
"""


def lef_areas():
    lef = (LIB / "lef" / (LIBRARY + ".lef")).read_text()
    areas = {}
    for block in re.finditer(r"^MACRO\s+(\S+)\n(.*?)^END\s+\1\s*$", lef, re.M | re.S):
        size = re.search(r"SIZE\s+([\d.]+)\s+BY\s+([\d.]+)\s*;", block.group(2))
        if size:
            areas[block.group(1)] = float(size.group(1)) * float(size.group(2))
    return areas


def cdl_cells():
    """Return CDL-ordered ports with directions and functions from the manifest."""
    manifest = json.loads((LIB / "manifest.json").read_text())
    cdl = (LIB / "cdl" / (LIBRARY + ".cdl")).read_text()
    return char_spice.parse_cdl(cdl, manifest)


def emit_input_pin(out, cin, cell, pin):
    """Emit an input pin, stating explicitly when its capacitance is unknown.

    A ramp into an undriven storage node integrates a DC path, not a
    capacitance; those values are dropped upstream. Publishing 0 fF for them
    would understate the load the cell presents to the previous stage, and a
    zero is indistinguishable from a real measurement.
    """
    out.append("    pin (%s) {" % pin)
    out.append("      direction : input;")
    cap_f = cin.get(cell, {}).get(pin)
    if cap_f is None:
        out.append("      /* capacitance: UNMEASURED - the ramp captured a DC")
        out.append("         path through an undriven storage node, so the")
        out.append("         integrated charge is not a pin capacitance. */")
    else:
        out.append("      capacitance : %.4f;" % (cap_f * 1e15))
    out.append("    }")


def _complete_grid(values, slews, loads):
    expected = {(slew, load) for slew in slews for load in loads}
    if not expected or not expected.issubset(values):
        return None
    return [[values[(slew, load)] for load in loads] for slew in slews]


def _complete_loads(values, loads):
    if not loads or not all(load in values for load in loads):
        return None
    return [values[load] for load in loads]


def _table_lines(name, template, rows, indent="        "):
    lines = ["%s%s (%s) {" % (indent, name, template)]
    if len(rows) == 1:
        lines.append('%s  values ("%s");' %
                     (indent, ", ".join("%.6f" % (value * 1e9) for value in rows[0])))
    else:
        lines.append("%s  values (%s);" %
                     (indent, ", ".join('"%s"' % ", ".join(
                         "%.6f" % (value * 1e9) for value in row) for row in rows)))
    lines.append("%s}" % indent)
    return lines


def _function_sense(expression, pin, inputs):
    others = [name for name in inputs if name != pin]
    senses = set()
    for bits in itertools.product((0, 1), repeat=len(others)):
        values = dict(zip(others, bits))
        values[pin] = 0
        low = char_spice._eval_expression(expression, values)
        values[pin] = 1
        high = char_spice._eval_expression(expression, values)
        if isinstance(low, bool) and isinstance(high, bool) and low != high:
            senses.add("positive" if high else "negative")
    if senses == {"positive"}:
        return "positive_unate"
    if senses == {"negative"}:
        return "negative_unate"
    return "non_unate"


def render_library(points, seq, cin, areas, cells, name=LIBRARY + "_9t_research"):
    """Render measured arcs only; absent grid points are never padded."""
    loads = sorted({point["load_f"] for point in points})
    slews = sorted({point["slew_s"] for point in points if point.get("slew_s") is not None})
    seq_loads = sorted({point["load_f"] for point in seq})
    table = defaultdict(dict)
    for point in points:
        key = (point["cell"], point["input"], point["output"], point["kind"])
        table[key][(point["slew_s"], point["load_f"])] = point["value"]

    seq_table = defaultdict(dict)
    for point in seq:
        timing_type = point.get("timing_type")
        if timing_type not in ("rising_edge", "falling_edge"):
            continue
        key = (point["cell"], point["input"], point["output"],
               timing_type, point["kind"])
        seq_table[key][point["load_f"]] = point["value"]

    cell_names = sorted({point["cell"] for point in points}
                        | {point["cell"] for point in seq})
    if not cell_names:
        raise ValueError("no measured timing data; refusing to emit an empty research library")
    out = [HEADER, "library (%s) {" % name]
    out.extend(["  delay_model : table_lookup;",
                '  time_unit : "1ns";',
                '  voltage_unit : "1V";',
                '  current_unit : "1mA";',
                '  leakage_power_unit : "1uW";',
                "  capacitive_load_unit (1, ff);",
                '  pulling_resistance_unit : "1kohm";',
                "  input_threshold_pct_rise : 50.0;",
                "  input_threshold_pct_fall : 50.0;",
                "  output_threshold_pct_rise : 50.0;",
                "  output_threshold_pct_fall : 50.0;",
                "  slew_lower_threshold_pct_rise : 10.0;",
                "  slew_lower_threshold_pct_fall : 10.0;",
                "  slew_upper_threshold_pct_rise : 90.0;",
                "  slew_upper_threshold_pct_fall : 90.0;",
                "  nom_process : 1.0;",
                "  nom_temperature : 25.0;",
                "  nom_voltage : 5.0;",
                "  operating_conditions (typical) {",
                "    process : 1.0; temperature : 25.0; voltage : 5.0;",
                "  }",
                "  default_operating_conditions : typical;"])
    if loads and slews:
        # JSON slew_s is the full PULSE ramp; Liberty uses its 10-90% duration.
        out.extend(["  lu_table_template (nldm_2x3) {",
                    "    variable_1 : input_net_transition;",
                    "    variable_2 : total_output_net_capacitance;",
                    '    index_1 ("%s");' % ", ".join("%.3f" % (s * 0.8e9) for s in slews),
                    '    index_2 ("%s");' % ", ".join("%.1f" % load for load in loads),
                    "  }"])
    if seq_loads:
        out.extend(["  lu_table_template (nldm_1xn) {",
                    "    variable_1 : total_output_net_capacitance;",
                    '    index_1 ("%s");' % ", ".join("%.1f" % load for load in seq_loads),
                    "  }"])

    for cell in cell_names:
        metadata = cells.get(cell)
        if metadata is None:
            print("skip %s: missing manifest metadata" % cell)
            continue
        out.append("  cell (%s) {" % cell)
        out.append("    area : %.3f;" % areas.get(cell, 0.0))
        for pin in metadata["inputs"]:
            emit_input_pin(out, cin, cell, pin)
        for pin in metadata["outputs"]:
            out.append("    pin (%s) {" % pin)
            out.append("      direction : output;")
            has_combinational_arc = any(
                point["cell"] == cell and point["output"] == pin for point in points)
            expression = metadata["functions"].get(pin) if has_combinational_arc else None
            if expression is not None:
                function, three_state = char_spice._output_function(expression)
                out.append('      function : "%s";' % function)
                if three_state is not None:
                    out.append('      three_state : "%s";' % three_state)
                    out.append("      /* High-Z arcs require a measured loaded")
                    out.append("         transition; otherwise they are unmeasured. */")
            elif has_combinational_arc:
                out.append("      /* function : UNMEASURED - manifest Verilog")
                out.append("         has no supported combinational assignment. */")

            sources = sorted({point["input"] for point in points
                              if point["cell"] == cell and point["output"] == pin})
            for source in sources:
                arc_tables = []
                for kind, table_name in (("drise", "cell_rise"),
                                         ("dfall", "cell_fall"),
                                         ("trans_rise", "rise_transition"),
                                         ("trans_fall", "fall_transition")):
                    values = table.get((cell, source, pin, kind), {})
                    grid = _complete_grid(values, slews, loads)
                    if grid is None:
                        if values:
                            print("skip incomplete arc %s.%s %s %s"
                                  % (cell, pin, source, kind))
                        continue
                    arc_tables.append((table_name, grid))
                if not arc_tables:
                    continue
                expression = metadata["functions"].get(pin)
                sense = (_function_sense(expression, source, metadata["inputs"])
                         if expression is not None else "non_unate")
                out.extend(["      timing () {",
                            '        related_pin : "%s";' % source,
                            "        timing_sense : %s;" % sense])
                for table_name, grid in arc_tables:
                    out.extend(_table_lines(table_name, "nldm_2x3", grid))
                out.append("      }")

            seq_arcs = sorted({(point["input"], point["timing_type"])
                               for point in seq
                               if point["cell"] == cell and point["output"] == pin
                               and point.get("timing_type") in
                               ("rising_edge", "falling_edge")})
            for source, timing_type in seq_arcs:
                arc_tables = []
                for kind, table_name in (("drise", "cell_rise"),
                                         ("dfall", "cell_fall"),
                                         ("trans_rise", "rise_transition"),
                                         ("trans_fall", "fall_transition")):
                    values = seq_table.get((cell, source, pin, timing_type, kind), {})
                    row = _complete_loads(values, seq_loads)
                    if row is None:
                        if values:
                            print("skip incomplete sequential arc %s.%s %s %s %s"
                                  % (cell, pin, source, timing_type, kind))
                        continue
                    arc_tables.append((table_name, [row]))
                if not arc_tables:
                    continue
                out.extend(["      timing () {",
                            '        related_pin : "%s";' % source,
                            "        timing_type : %s;" % timing_type])
                for table_name, row in arc_tables:
                    out.extend(_table_lines(table_name, "nldm_1xn", row))
                out.append("      }")
            out.append("    }")
        out.append("  }")
    out.append("}")
    return "\n".join(out) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--name", default=LIBRARY + "_9t_research")
    args = parser.parse_args()

    data = json.loads(args.input.read_text())
    points = data.get("points", [])
    cin_path = args.input.with_name("cin.json")
    cin = json.loads(cin_path.read_text()) if cin_path.is_file() else {}
    for cell, pins in list(cin.items()):
        for pin, value in list(pins.items()):
            if value > 200e-15:
                print("drop non-physical Cin %s.%s = %.1f fF" % (cell, pin, value * 1e15))
                pins.pop(pin)
    seq_path = args.input.with_name("sequential.json")
    seq = json.loads(seq_path.read_text()).get("points", []) if seq_path.is_file() else []
    text = render_library(points, seq, cin, lef_areas(), cdl_cells(), args.name)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(text)
    print("wrote %s (%d cells)" % (args.output,
                                   len({point["cell"] for point in points}
                                       | {point["cell"] for point in seq})))


if __name__ == "__main__":
    raise SystemExit(main())
