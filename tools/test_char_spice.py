"""Focused waveform-to-record and Liberty consumer regressions."""
from __future__ import annotations

import unittest

try:
    from . import char_liberty, char_spice
except ImportError:
    import char_liberty
    import char_spice


NS = 1e-9


def signal(values):
    return [(time * NS, voltage) for time, voltage in values]


def columns(clock, outputs):
    result = {0: clock}
    index = 1
    for _ in char_spice.LOADS_F:
        for output in outputs:
            result[index] = output
            index += 1
    return result


def cell(name, inputs, outputs, verilog):
    return {"name": name, "inputs": inputs, "outputs": outputs,
            "functions": char_spice._verilog_functions(verilog)}


def digital_trace(events, initial=0, end=14.0, width=0.2):
    """Create linear rail-to-rail transitions centered at event times in ns."""
    state = initial
    samples = [(0.0, 5.0 * state)]
    for time, next_state in events:
        samples.append(((time - width / 2) * NS, 5.0 * state))
        samples.append(((time + width / 2) * NS, 5.0 * next_state))
        state = next_state
    samples.append((end * NS, 5.0 * state))
    return samples


def clock_trace():
    return signal([(0.0, 0), (0.9, 0), (1.1, 5), (2.9, 5), (3.1, 0),
                   (4.9, 0), (5.1, 5), (6.9, 5), (7.1, 0),
                   (8.9, 0), (9.1, 5), (10.9, 5), (11.1, 0), (13.0, 0)])


class CharacterizationRegressions(unittest.TestCase):
    def test_noninverting_buffer_uses_observed_edge_and_full_input_window(self):
        source = signal([(0, 0), (1, 0), (2, 5), (4.5, 5), (5.5, 0),
                         (9, 0), (10, 5), (12, 5), (13, 0)])
        output = signal([(0, 0), (2.1, 0), (2.5, 2.5), (2.9, 5),
                         (5.6, 5), (6.0, 2.5), (6.4, 0), (9, 0), (10, 0)])
        buffer = cell("BUFX1", ["A"], ["Y"], "assign Y = A;")

        points = char_spice.analyse(columns(source, [output]), buffer, "A", ["Y"])
        delays = {point["kind"]: point["value"] for point in points
                  if point["kind"] in ("drise", "dfall")}
        self.assertEqual(set(delays), {"drise", "dfall"})
        self.assertAlmostEqual(delays["drise"], 1.0 * NS, delta=1e-12)
        self.assertAlmostEqual(delays["dfall"], 1.0 * NS, delta=1e-12)
        self.assertEqual({point["input_edge"] for point in points}, {"rising", "falling"})

        delayed_wrong_polarity = signal([(0, 0), (5.5, 0), (6.0, 2.5),
                                         (6.5, 5), (10, 5)])
        rejected = char_spice.analyse(columns(source, [delayed_wrong_polarity]),
                                      buffer, "A", ["Y"])
        self.assertEqual(rejected, [])

    def test_transition_onset_before_input_midpoint_is_measured(self):
        source = signal([(0, 0), (1, 0), (2, 5), (4.5, 5), (5.5, 0),
                         (9, 0), (10, 5)])
        output = signal([(0, 0), (1.2, 0), (1.3, 0.5), (1.6, 2.5),
                         (1.8, 4.5), (2.0, 5), (5.8, 5), (6.2, 0),
                         (9, 0), (10, 5)])
        buffer = cell("BUFX1", ["A"], ["Y"], "assign Y = A;")

        points = char_spice.analyse(columns(source, [output]), buffer, "A", ["Y"])
        rise_delay = next(point["value"] for point in points if point["kind"] == "drise")
        rise_transition = next(point["value"] for point in points
                               if point["kind"] == "trans_rise")
        self.assertAlmostEqual(rise_delay, 0.1 * NS, delta=1e-12)
        self.assertAlmostEqual(rise_transition, 0.5 * NS, delta=1e-12)

    def test_sensitization_covers_both_half_adder_outputs_without_promoting_tbuf(self):
        half_adder = cell("HAX1", ["A", "B"], ["SUM", "CO"],
                          "assign SUM = A ^ B; assign CO = A & B;")
        groups = char_spice._sensitizing_groups(half_adder, "A")
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["condition"], {"B": 1})
        self.assertEqual(set(groups[0]["outputs"]), {"SUM", "CO"})

        enabled_buffer = cell("TBUFX1", ["A", "EN"], ["Y"],
                              "assign Y = EN ? A : 1'bz;")
        self.assertIsNone(char_spice.sequential_clock(enabled_buffer))
        latch = cell("LATCHX1", ["D", "EN"], ["Q"], "")
        self.assertEqual(char_spice.sequential_clock(latch), "EN")

        full_adder = cell("FAX1", ["A", "B", "C"], ["SUM", "CO"],
                          "assign SUM = A ^ B ^ C; "
                          "assign CO = (A & B) | (C & (A ^ B));")
        full_groups = char_spice._sensitizing_groups(full_adder, "A")
        self.assertEqual(len(full_groups), 1)
        self.assertEqual(set(full_groups[0]["outputs"]), {"SUM", "CO"})

    def test_positive_and_negative_flops_measure_both_output_polarities(self):
        positive_q = digital_trace([(1.2, 1), (5.2, 0), (9.2, 1)])
        positive_qn = digital_trace([(1.2, 0), (5.2, 1), (9.2, 0)], initial=1)
        positive = char_spice.analyse_seq(
            columns(clock_trace(), [positive_q, positive_qn]),
            "DFFPOSX1", "CLK", ["Q", "QN"])
        for output in ("Q", "QN"):
            points = [point for point in positive if point["output"] == output]
            kinds = {point["kind"] for point in points}
            self.assertTrue({"drise", "dfall", "trans_rise", "trans_fall"}.issubset(kinds))
            self.assertEqual({point["timing_type"] for point in points}, {"rising_edge"})
            self.assertEqual({point["input"] for point in points}, {"CLK"})

        negative_q = digital_trace([(3.2, 1), (7.2, 0), (11.2, 1)])
        negative_qn = digital_trace([(3.2, 0), (7.2, 1), (11.2, 0)], initial=1)
        negative = char_spice.analyse_seq(
            columns(clock_trace(), [negative_q, negative_qn]),
            "DFFNEGX1", "CLK", ["Q", "QN"])
        for output in ("Q", "QN"):
            points = [point for point in negative if point["output"] == output]
            kinds = {point["kind"] for point in points}
            self.assertTrue({"drise", "dfall", "trans_rise", "trans_fall"}.issubset(kinds))
            self.assertEqual({point["timing_type"] for point in points}, {"falling_edge"})

    def test_inactive_clock_edge_has_no_sequential_arc(self):
        output = digital_trace([(1.2, 1)])
        points = char_spice.analyse_seq(columns(clock_trace(), [output]),
                                        "DFFNEGX1", "CLK", ["Q"])
        self.assertEqual(points, [])

    def test_liberty_groups_measured_tables_and_preserves_tristate_function(self):
        points = []
        for slew in (0.1 * NS, 0.5 * NS):
            for load in char_spice.LOADS_F:
                for kind, value in (("drise", 1.0 * NS), ("dfall", 1.2 * NS),
                                    ("trans_rise", 0.3 * NS),
                                    ("trans_fall", 0.4 * NS)):
                    points.append({"cell": "TBUF", "input": "A", "output": "Y",
                                   "kind": kind, "slew_s": slew,
                                   "load_f": load, "value": value})
        metadata = {"TBUF": cell("TBUF", ["A", "EN"], ["Y"],
                                  "assign Y = EN ? A : 1'bz;")}
        rendered = char_liberty.render_library(points, [], {}, {}, metadata)
        self.assertIn('function : "A";', rendered)
        self.assertIn('three_state : "!EN";', rendered)
        self.assertIn('related_pin : "A";', rendered)
        self.assertIn("timing_sense : positive_unate;", rendered)
        self.assertEqual(rendered.count("      timing () {"), 1)
        for table in ("cell_rise", "cell_fall", "rise_transition", "fall_transition"):
            self.assertIn(table + " (nldm_2x3)", rendered)

    def test_liberty_sequential_arc_uses_enable_and_does_not_zero_pad(self):
        seq = []
        for load in char_spice.LOADS_F:
            for kind, value in (("drise", 0.8 * NS), ("dfall", 0.9 * NS),
                                ("trans_rise", 0.2 * NS),
                                ("trans_fall", 0.3 * NS)):
                seq.append({"cell": "LATCH", "input": "EN", "output": "Q",
                            "timing_type": "rising_edge", "kind": kind,
                            "load_f": load, "slew_s": None, "value": value})
        metadata = {"LATCH": cell("LATCH", ["D", "EN"], ["Q"], "")}
        rendered = char_liberty.render_library([], seq, {}, {}, metadata)
        self.assertIn('related_pin : "EN";', rendered)
        self.assertIn("timing_type : rising_edge;", rendered)
        self.assertNotIn('related_pin : "CLK";', rendered)
        self.assertEqual(rendered.count("      timing () {"), 1)
        for table in ("cell_rise", "cell_fall", "rise_transition", "fall_transition"):
            self.assertIn(table + " (nldm_1xn)", rendered)

        incomplete = [point for point in seq if point["kind"] != "drise"
                      or point["load_f"] != 20.0]
        # A missing load is omitted, never represented as a fabricated zero.
        rendered_incomplete = char_liberty.render_library([], incomplete, {}, {}, metadata)
        self.assertNotIn("cell_rise (nldm_1xn)", rendered_incomplete)
        self.assertNotIn('values ("0.000000', rendered_incomplete)

    def test_empty_characterization_cannot_emit_timing_library(self):
        with self.assertRaises(ValueError):
            char_liberty.render_library([], [], {}, {}, {})


if __name__ == "__main__":
    unittest.main()
