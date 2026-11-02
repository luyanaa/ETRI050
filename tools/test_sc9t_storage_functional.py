"""Consumer-visible storage regressions against generated SPICE circuits."""
from __future__ import annotations

from dataclasses import asdict
import math
import json
import re
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "libs.tech/models/05cmos_model_260210.lib"


class GeneratedStorageFunctionalRegressions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import klayout.db as db
        except ImportError:
            try:
                import pya as db
            except ImportError:
                db = None
        if db is None:
            raise unittest.SkipTest("KLayout Python module unavailable")
        if not shutil.which("ngspice"):
            raise unittest.SkipTest("ngspice unavailable")
        if not MODEL.is_file():
            raise unittest.SkipTest("canonical MOS model library unavailable")

        try:
            from . import (gen_sc_9t, sc9t_combinational, sc9t_sequential,
                           verify_sc_9t, qualify_sc9t_storage)
        except ImportError:
            import gen_sc_9t
            import sc9t_combinational
            import sc9t_sequential
            import verify_sc_9t
            import qualify_sc9t_storage

        cls._temporary = tempfile.TemporaryDirectory(prefix="sc9t-storage-functional-")
        output = Path(cls._temporary.name)
        layout = db.Layout()
        layout.dbu = .001
        specs = [gen_sc_9t.build_inverter(layout)]
        specs += sc9t_combinational.build_cells(layout, ROOT)
        specs += sc9t_sequential.build_cells(layout, ROOT)
        gen_sc_9t.add_pin_landings(layout, specs)
        gen_sc_9t.publish_pin_metal(layout, specs)
        cls.gds = output / "generated.gds"
        layout.write(str(cls.gds))
        cls.netlist = output / "generated.cdl"
        circuits = ("* Generated storage circuits for consumer-visible regression.\n\n"
                    + "\n".join(spec.cdl.strip() + "\n" for spec in specs))
        # Native Magic SPICE uses lowercase directives; node names stay intact.
        cls.netlist.write_text(circuits.replace(".SUBCKT", ".subckt")
                               .replace(".ENDS", ".ends"))
        cls.specs = {spec.name: asdict(spec) for spec in specs
                     if spec.name in ("INVX1", "DFFPOSX1", "DFFSRX1",
                                      "LATCHX1", "LATCHSRX1")}
        cls.output = output
        cls.functional_simulation = staticmethod(verify_sc_9t.functional_simulation)
        cls.qualifier = qualify_sc9t_storage

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, "_temporary"):
            cls._temporary.cleanup()

    def test_ordinary_dff_qualification_rejects_extra_or_missing_devices(self):
        for count in (17, 19):
            with self.subTest(mos_count=count):
                lines = self.specs["DFFPOSX1"]["cdl"].splitlines()
                if count == 17:
                    del lines[next(i for i, line in enumerate(lines)
                                   if line.lstrip().upper().startswith("M"))]
                else:
                    end = next(i for i, line in enumerate(lines)
                               if line.lstrip().lower().startswith(".ends"))
                    lines.insert(end, "MEXTRA VSS VSS VSS VSS nmos4 W=3u L=0.5u")
                netlist = self.output / ("count_%d.spice" % count)
                netlist.write_text("\n".join(lines) + "\n")
                result = self.qualifier.run_current_case(
                    netlist, "DFFPOSX1", self.qualifier.topology(netlist, "DFFPOSX1"),
                    5.0, .1, 200e-12, "trap", self.output / ("count_%d" % count),
                    MODEL, False)
                self.assertFalse(result["passed"], result)
                self.assertEqual(result["ordinary_mos_count"]["expected_mos_count"], 18)
                self.assertEqual(result["ordinary_mos_count"]["observed_mos_count"], count)

    @unittest.skipUnless(shutil.which("magic"), "Magic unavailable")
    def test_single_enable_latch_rc_captures_then_holds_both_bits(self):
        rc = self.qualifier.extract_all_net_rc(
            self.gds, "LATCHNAND1", self.output / "single_latch_rc")
        self.assertTrue(rc.get("passed"), rc)
        netlist = Path(rc["netlist"])
        result = self.qualifier.run_current_case(
            netlist, "LATCHNAND1", self.qualifier.topology(netlist, "LATCHNAND1"),
            5.0, .1, 200e-12, "trap", self.output / "single_latch_retention",
            MODEL, False)
        self.assertTrue(result.get("passed"), result)
        expected = {"capture_bit_1": 1, "hold_1_EN0": 1, "hold_20us_bit_1": 1,
                    "capture_bit_0": 0, "hold_0_EN0": 0, "hold_20us_bit_0": 0}
        for load, trace in result["trace"]["instances"].items():
            samples = trace["functional"]["samples"]
            for window in ("retention_1", "retention_2"):
                retained = trace["kcl"]["windows"][window]
                self.assertGreaterEqual(retained["duration_s"], 20e-6)
                self.assertTrue(retained["continuous_state_passed"], retained)
            for label, level in expected.items():
                with self.subTest(load=load, state=label):
                    self.assertEqual(samples[label]["observed"], level, samples[label])
                    if level:
                        self.assertGreaterEqual(samples[label]["voltage_v"], 4.8)
                    else:
                        self.assertLessEqual(abs(samples[label]["voltage_v"]), .2)

    @unittest.skipUnless(shutil.which("magic"), "Magic unavailable")
    def test_fine_step_dff_rc_retention_reaches_complete_protocol_end(self):
        rc = self.qualifier.extract_all_net_rc(
            self.gds, "DFFPOSX1", self.output / "fine_step_dff_rc")
        self.assertTrue(rc.get("passed"), rc)
        netlist = Path(rc["netlist"])
        result = self.qualifier.run_current_case(
            netlist, "DFFPOSX1", self.qualifier.topology(netlist, "DFFPOSX1"),
            5.0, .1, 50e-12, "trap", self.output / "fine_step_dff_retention",
            MODEL, False)
        self.assertTrue(result.get("passed"), result)
        trace = result["trace"]
        self.assertGreaterEqual(trace["time_coverage_s"][1],
                                trace["required_coverage_end_s"])
        self.assertLessEqual(trace["actual_maximum_step_s"], 50e-12 * 1.00001)
        for load in trace["instances"].values():
            for window in ("retention_1", "retention_2"):
                retained = load["kcl"]["windows"][window]
                self.assertGreaterEqual(retained["duration_s"], 20e-6)
                self.assertTrue(retained["continuous_state_passed"], retained)
            samples = load["functional"]["samples"]
            self.assertEqual(samples["hold_20us_bit_1"]["observed"], 1)
            self.assertEqual(samples["hold_20us_bit_0"]["observed"], 0)

    def test_resolved_edges_preserve_passive_rc_charge_work_and_quiet_tail(self):
        directory = self.output / "resolved_rc"
        directory.mkdir()
        points = self.qualifier._resolved_pwl_points(
            [(0.0, 0.0), (10.0, 0.0), (10.1, 5.0)], 1000.0)
        waveform = " ".join("%sn %s" % (
            self.qualifier.spice_number(time),
            self.qualifier.spice_number(value)) for time, value in points)
        hmax = 200e-12 * (1.0 - 1e-6)
        stop = hmax * math.ceil(1e-6 / hmax)
        data = directory / "trace.dat"
        lines = [
            "Positive passive RC edge-resolution regression",
            "VCLK src 0 PWL(%s)" % waveform,
            "RDRV src load 1", "CPIN load 0 30f", ".options method=trap",
            ".tran %s %s 0 %s" % tuple(
                self.qualifier.spice_number(value)
                for value in (hmax, stop, hmax)),
            ".control", "set num_threads=1", "set numdgt=17",
            "set wr_singlescale", "set wr_vecnames", "run",
            "wrdata %s v(src) v(load) i(VCLK)" % data,
            "quit", ".endc", ".end"]
        deck = directory / "control.spice"
        deck.write_text("\n".join(lines) + "\n")
        run = subprocess.run(["ngspice", "-b", str(deck)], cwd=directory,
                             capture_output=True, text=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        rows = [tuple(map(float, line.split()))
                for line in data.read_text().splitlines()[1:]]
        self.assertEqual(rows[0][0], 0.0)
        self.assertGreaterEqual(rows[-1][0], 1e-6)
        energy = [0.0] * 4
        for left, right in zip(rows, rows[1:]):
            interval = self.qualifier._power_interval(
                -left[1] * left[3], -right[1] * right[3],
                right[0] - left[0])
            for index, value in enumerate(interval):
                energy[index] += value
        net, positive, negative, gross = energy
        capacitance, rise = 30e-15, .1e-9
        tau = capacitance  # R=1 ohm.
        expected = (.5 * capacitance * 25.0 +
                    (capacitance * 5.0 / rise) ** 2 *
                    (rise - tau * -math.expm1(-rise / tau)))
        self.assertAlmostEqual(net, expected, delta=.01 * expected)
        self.assertAlmostEqual(gross, expected, delta=.01 * expected)
        self.assertLess(negative, .001 * expected)
        self.assertAlmostEqual(net, positive - negative, delta=1e-22)
        self.assertAlmostEqual(gross, positive + negative, delta=1e-22)
        tail_currents = [-row[3] for row in rows if row[0] >= 11.1e-9]
        self.assertLess(max(tail_currents) - min(tail_currents), 1e-12)

    def test_mos_bias_probes_measure_real_public_terminal_voltages(self):
        directory = self.output / "dc_bias"
        directory.mkdir()
        graph = self.qualifier.topology(self.netlist, "INVX1")
        external = {port: "DUT0_" + port for port in graph["ports"]}
        lines = ["Generated inverter physical-bias regression",
                 '.lib "%s" MOS' % MODEL, '.include "%s"' % self.netlist,
                 ".temp 25", "VDD DUT0_VDD 0 5", "VSS DUT0_VSS 0 0",
                 "VA DUT0_A 0 0",
                 "XDUT0 " + " ".join(external[port] for port in graph["ports"]) + " INVX1"]
        lines += [".tran 5p 1n", ".control", "set num_threads=1",
                  "set numdgt=17", "run"]
        lines += self.qualifier._topology_measure_commands(graph, 0)
        lines += ["quit", ".endc", ".end"]
        deck = directory / "bias.spice"
        deck.write_text("\n".join(lines) + "\n")
        run = subprocess.run(["ngspice", "-b", str(deck)], cwd=directory,
                             capture_output=True, text=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        values = {name.lower(): float(value) for name, value in re.findall(
            r"(?im)^\s*(m\d+_vgs_(?:min|max)_0)\s*=\s*([+\-0-9.eE]+)",
            run.stdout + run.stderr)}
        for index, mos in enumerate(graph["mos"]):
            expected = -5.0 if mos["bulk"] == "VDD" else 0.0
            for bound in ("min", "max"):
                self.assertAlmostEqual(values["m%d_vgs_%s_0" % (index, bound)],
                                       expected, delta=1e-6)

    def simulate(self, name):
        result = self.functional_simulation(
            self.netlist, self.specs[name], self.output / name)
        self.assertTrue(result.get("passed"), json.dumps(result, indent=2))
        return {row["stimulus"]: row for row in result["samples"]}

    def assert_pin_levels(self, observations, expected):
        for stimulus, level in expected.items():
            with self.subTest(stimulus=stimulus):
                self.assertIn(stimulus, observations)
                row = observations[stimulus]
                self.assertEqual(row["expected"], level)
                self.assertTrue(row["passed"], row)
                if level:
                    self.assertGreaterEqual(row["voltage"], 4.8, row)
                else:
                    self.assertLessEqual(row["voltage"], .2, row)

    def test_dffsr_release_priority_and_hold_at_public_q(self):
        observations = self.simulate("DFFSRX1")
        expected = {
            "low_async_reset_assert": 0,
            "low_reset_release_hold": 0,
            "low_async_set_assert": 1,
            "low_set_release_hold": 1,
            "low_set_priority_both_asserted": 1,
            "low_both_release_R_first": 1,
            "low_both_release_R_then_S": 1,
            "low_both_release_S_first_priority": 1,
            "low_both_release_S_first": 0,
            "low_both_release_S_then_R": 0,
            "low_simultaneous_release_set_assert": 1,
            "low_simultaneous_release_both_asserted": 1,
            "low_simultaneous_release_hold": 1,
            "high_async_set_assert": 1,
            "high_set_release_hold": 1,
            "high_async_reset_assert": 0,
            "high_reset_release_hold": 0,
            "high_set_priority_both_asserted": 1,
            "high_both_release_R_first": 1,
            "high_both_release_R_then_S": 1,
            "high_both_release_S_first_priority": 1,
            "high_both_release_S_first": 0,
            "high_both_release_S_then_R": 0,
            "high_simultaneous_release_set_assert": 1,
            "high_simultaneous_release_both_asserted": 1,
            "high_simultaneous_release_hold": 1,
        }
        self.assert_pin_levels(observations, expected)

    def test_positive_edge_dff_captures_and_holds_at_4v5_with_100ff_load(self):
        result = self.functional_simulation(
            self.netlist, self.specs["DFFPOSX1"],
            self.output / "DFFPOSX1_4v5_100fF",
            supply_v=4.5, load_f=100e-15)
        self.assertTrue(result.get("passed"), json.dumps(result, indent=2))
        for row in result["samples"]:
            with self.subTest(stimulus=row["stimulus"]):
                self.assertTrue(row["passed"], row)
                if row["expected"]:
                    self.assertGreaterEqual(row["voltage"], 4.32, row)
                else:
                    self.assertLessEqual(row["voltage"], .18, row)
                self.assertTrue(row["inputs_passed"], row["inputs"])

    def test_dual_enable_latch_holds_both_states_for_all_disabled_combinations(self):
        observations = self.simulate("LATCHX1")
        self.assert_pin_levels(observations, {
            "hold_1_EN0_ENB0": 1,
            "hold_1_EN0_ENB1": 1,
            "hold_1_EN1_ENB1": 1,
            "write_0_after_hold_1": 0,
            "hold_0_EN0_ENB0": 0,
            "hold_0_EN0_ENB1": 0,
            "hold_0_EN1_ENB1": 0,
        })

    def test_latchsr_simultaneous_release_holds_then_resumes_data(self):
        if not shutil.which("iverilog") or not shutil.which("vvp"):
            self.skipTest("Icarus Verilog compiler/runtime unavailable")

        module = self.output / "LATCHSRX1.v"
        module.write_text(self.specs["LATCHSRX1"]["verilog"])
        testbench = self.output / "tb_latchsrx1.v"
        testbench.write_text("""`timescale 1ns/1ps
module tb;
reg D, EN, SB, RB;
wire Q;
LATCHSRX1 dut(.D(D), .EN(EN), .SB(SB), .RB(RB), .Q(Q));
initial begin
    D = 1; EN = 0; SB = 0; RB = 0;
    #1;
    if (Q !== 1'b1) $fatal(1, "both asserted: set priority");
    SB = 1; RB = 1;
    #1;
    if (Q !== 1'b1) $fatal(1, "simultaneous release: hold set");
    D = 0;
    #1;
    if (Q !== 1'b1) $fatal(1, "disabled release: retain set");
    EN = 1;
    #1;
    if (Q !== 1'b0) $fatal(1, "enabled latch: resume D");
    D = 1;
    #1;
    if (Q !== 1'b1) $fatal(1, "enabled latch: follow D");
    EN = 0; D = 0;
    #1;
    if (Q !== 1'b1) $fatal(1, "disabled latch: hold after write");
    $display("LATCHSR_RELEASE_PASS");
    $finish;
end
endmodule
""")
        binary = self.output / "latchsrx1.vvp"
        compile_result = subprocess.run(
            ["iverilog", "-g2012", "-s", "tb", "-o", str(binary),
             str(module), str(testbench)],
            capture_output=True, text=True, timeout=10)
        self.assertEqual(compile_result.returncode, 0,
                         compile_result.stdout + compile_result.stderr)
        try:
            simulation = subprocess.run(
                ["vvp", str(binary)], capture_output=True, text=True, timeout=3)
        except subprocess.TimeoutExpired as error:
            self.fail("generated LATCHSRX1 hung during consumer protocol: "
                      + str(error))
        self.assertEqual(simulation.returncode, 0,
                         simulation.stdout + simulation.stderr)
        self.assertIn("LATCHSR_RELEASE_PASS", simulation.stdout)


class StorageNumericalMeasurementRegressions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import klayout.db
        except ImportError:
            try:
                import pya
            except ImportError:
                raise unittest.SkipTest("KLayout Python module unavailable")
        try:
            from . import qualify_sc9t_storage as qualifier
        except ImportError:
            import qualify_sc9t_storage as qualifier
        cls.qualifier = qualifier
        cls.integrate = staticmethod(qualifier._signed_integrals)


    def test_energy_is_additive_across_a_nonzero_power_boundary(self):
        before = self.integrate(-2e-3, -.6e-3, .7e-9)
        after = self.integrate(-.6e-3, 4e-3, 2.3e-9)
        self.assertAlmostEqual(before[0] + after[0], 4e-12, delta=1e-24)
        self.assertAlmostEqual(before[1] + after[1], 1e-12, delta=1e-24)

    def test_source_power_components_are_independent_integrals(self):
        net, positive, negative, gross = self.qualifier._power_interval(
            -2e-3, 4e-3, 3e-9)
        self.assertAlmostEqual(net, 3e-12, delta=1e-24)
        self.assertAlmostEqual(positive, 4e-12, delta=1e-24)
        self.assertAlmostEqual(negative, 1e-12, delta=1e-24)
        self.assertAlmostEqual(gross, 5e-12, delta=1e-24)
        summary = self.qualifier._power_summary({
            "net_j": net, "positive_j": positive,
            "negative_j": negative, "gross_j": gross})
        self.assertTrue(summary["identities_passed"], summary)
        inconsistent = self.qualifier._power_summary({
            "net_j": 4e-12, "positive_j": positive,
            "negative_j": negative, "gross_j": gross})
        self.assertFalse(inconsistent["identities_passed"], inconsistent)

    def test_quiet_current_rms_removes_dc_before_method_comparison(self):
        mean, total_rms, ac_rms = self.qualifier._time_weighted_rms(
            6.0, 18.5, 2.0)
        self.assertAlmostEqual(mean, 3.0)
        self.assertAlmostEqual(total_rms, math.sqrt(9.25))
        self.assertAlmostEqual(ac_rms, .5)
        self.assertNotAlmostEqual(ac_rms, total_rms)



    def test_partial_solver_matrix_cannot_pass(self):
        result = self.qualifier.compare_solvers([], "DFFPOSX1", 5.0)
        self.assertFalse(result["passed"])
        self.assertFalse(result["matrix_coverage"]["passed"])
        self.assertEqual(result["matrix_coverage"]["expected_case_count"], 12)
        self.assertEqual(len(result["matrix_coverage"]["missing_cases"]), 12)

    def test_retention_detects_wrong_state_between_correct_endpoint_samples(self):
        instance = {
            "name": "load_20fF", "q_vector": "v(DUT0_Q)",
            "branches": {"VDD": "i(VDD_SRC0)", "VSS": "i(VSS_SENSE0)",
                         "D": "i(VD_SRC0)", "Q": "i(VQ_SENSE0)"},
            "voltage_sources": {"VDD_SRC0": "DUT0_VDD",
                                "VSS_SENSE0": "DUT0_VSS", "VQ_SENSE0": "DUT0_Q",
                                "VD_SRC0": "DUT0_D"},
            "input_vectors": {"D": "v(DUT0_D)"}}
        columns = ("time v(dut0_q) v(dut0_vdd) v(dut0_vss) v(dut0_d) "
                   "i(vdd_src0) i(vss_sense0) i(vq_sense0) i(vd_src0)")
        times = (0.0, 1e-6, 9e-6, 10e-6, 11e-6, 21e-6, 22e-6, 23e-6, 24e-6)
        with tempfile.TemporaryDirectory() as temporary:
            for glitch in (False, True):
                with self.subTest(mid_window_glitch=glitch):
                    directory = Path(temporary) / str(glitch)
                    directory.mkdir()
                    trace = directory / "currents.dat"
                    rows = [(time_s, 0.0 if glitch and time_s == 10e-6 else 5.0,
                             5.0, 0.0, 5.0, 0.0, 0.0, 0.0, 0.0) for time_s in times]
                    trace.write_text(columns + "\n" + "\n".join(
                        " ".join("%.17g" % value for value in row)
                        for row in rows) + "\n")
                    summary = self.qualifier.reduce_trace(
                        trace, [instance],
                        {"load_20fF": [(1e-6, "capture", 1),
                                       (22e-6, "retained", 1)]},
                        23e-6, 5.0, directory, maxstep_s=11e-6,
                        input_waveforms={"D": ((0.0, 23e-6), (5.0, 5.0))},
                        rail_expectations=[(0.0, "D", 5.0, "D_initial"),
                                           (23e-6, "D", 5.0, "D_stop")],
                        retention_windows={"retention_1": (1e-6, 22e-6)},
                        retention_states={"retention_1": 1})
                    measured = summary["instances"]["load_20fF"]
                    self.assertTrue(measured["functional"]["passed"])
                    retained = measured["kcl"]["windows"]["retention_1"]
                    self.assertTrue(retained["coverage_passed"])
                    self.assertTrue(retained["charge_passed"])
                    self.assertEqual(retained["continuous_state_passed"], not glitch)
                    self.assertEqual(summary["passed"], not glitch, summary)

    def test_guarded_trace_requires_coverage_beyond_exact_analysis_stop(self):
        stop_s, guard_s = 30e-6, 10e-6
        times = (0.0, 10e-6, 20e-6, 29.5e-6, 30e-6,
                 30.5e-6, 39.5e-6, 40e-6)
        columns = ("time v(dut0_q) v(dut0_d) v(dut0_clk) v(dut0_vdd) "
                   "v(dut0_vss) i(vdd_src0) i(vss_sense0) i(vd_src0) "
                   "i(vclk_src0) i(vq_sense0)")
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            trace, output = directory / "currents.dat", directory / "reduced"
            output.mkdir()
            rows = []
            for time_s in times:
                vdd_current = -1e-3 if time_s <= stop_s else -10e-3
                rows.append((time_s, 5.0, 5.0, 5.0, 5.0, 0.0,
                             vdd_current, -vdd_current, 0.0, 0.0, 0.0))
            trace.write_text(columns + "\n" + "\n".join(
                " ".join("%.17g" % value for value in row) for row in rows) + "\n")
            instance = {
                "name": "load_20fF", "q_vector": "v(DUT0_Q)",
                "branches": {
                    "VDD": "i(VDD_SRC0)", "VSS": "i(VSS_SENSE0)",
                    "D": "i(VD_SRC0)", "CLK": "i(VCLK_SRC0)",
                    "Q": "i(VQ_SENSE0)"},
                "voltage_sources": {
                    "VDD_SRC0": "DUT0_VDD", "VSS_SENSE0": "DUT0_VSS",
                    "VD_SRC0": "DUT0_D", "VCLK_SRC0": "DUT0_CLK",
                    "VQ_SENSE0": "DUT0_Q"},
                "input_vectors": {"D": "v(DUT0_D)", "CLK": "v(DUT0_CLK)"}}
            summary = self.qualifier.reduce_trace(
                trace, [instance],
                {"load_20fF": [(5e-6, "capture", 1),
                               (25e-6, "retained", 1),
                               (stop_s, "analysis_stop", 1)]},
                stop_s, 5.0, output, maxstep_s=10e-6,
                input_waveforms={
                    "D": ((0.0, stop_s), (5.0, 5.0)),
                    "CLK": ((0.0, stop_s), (5.0, 5.0))},
                rail_expectations=[
                    (0.0, "D", 5.0, "D_initial"),
                    (stop_s, "D", 5.0, "D_stop"),
                    (0.0, "CLK", 5.0, "CLK_initial"),
                    (stop_s, "CLK", 5.0, "CLK_stop")],
                power_comparison_start_s=5e-6,
                retention_windows={
                    "retention_1": (5e-6, 25e-6),
                    "retention_2": (7e-6, 27e-6)},
                coverage_guard_s=guard_s)
        result = summary["instances"]["load_20fF"]
        power = result["source_power_integrals"]
        self.assertTrue(summary["passed"], summary)
        self.assertTrue(summary["full_time_coverage_passed"], summary)
        self.assertGreaterEqual(summary["time_coverage_s"][1], stop_s + guard_s)
        self.assertLessEqual(summary["actual_maximum_step_s"], 10e-6)
        self.assertAlmostEqual(power["full_window"]["net_j"], 1.5e-7, delta=1e-15)
        self.assertTrue(power["window_partition"]["passed"], power)
        self.assertTrue(result["input_rails_passed"], result["input_rail_samples"])
        self.assertTrue(result["kcl"]["windows"]["retention_1"]["passed"])
        self.assertTrue(result["kcl"]["windows"]["retention_2"]["passed"])

if __name__ == "__main__":
    unittest.main()
