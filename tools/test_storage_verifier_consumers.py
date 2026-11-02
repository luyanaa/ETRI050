"""Regressions for hierarchical SPICE consumers and extracted port ordering."""
from dataclasses import asdict
import math
from pathlib import Path
import re
import shutil
import tempfile
import unittest

from verify_netgen import NetlistError, _parse_netlist, _reachable_circuits


_HIERARCHICAL_BUFFER = """\
.SUBCKT INVX1 A Y VDD VSS
MN Y A VSS VSS nmos4 W=3u L=0.5u
MP Y A VDD VDD pmos4 W=6u L=0.5u
.ENDS INVX1
.SUBCKT BUFX2 A Y VDD VSS
X1 A n1 VDD VSS INVX1
X2 n1 Y VDD VSS INVX1
.ENDS BUFX2
"""


class HierarchicalInstanceArityTests(unittest.TestCase):
    def parse_buffer(self, text):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "hierarchical.spice"
            path.write_text(text, encoding="utf-8")
            netlist = _parse_netlist(path)
            return _reachable_circuits(netlist, "BUFX2")

    def test_four_node_hierarchical_instances_reach_their_devices(self):
        _, device_count, _, _ = self.parse_buffer(_HIERARCHICAL_BUFFER)
        self.assertEqual(device_count, 4)

    def test_under_and_over_arity_hierarchies_are_rejected(self):
        for instance in ("X1 A n1 VSS INVX1", "X1 A n1 VDD VSS EXTRA INVX1"):
            with self.subTest(instance=instance):
                text = _HIERARCHICAL_BUFFER.replace(
                    "X1 A n1 VDD VSS INVX1", instance, 1)
                with self.assertRaises(NetlistError):
                    self.parse_buffer(text)


class ExtractedTimingPortOrderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import klayout.db as db
        except ImportError:
            try:
                import pya as db
            except ImportError:
                raise unittest.SkipTest("KLayout Python module unavailable")
        import gen_sc_9t
        import verify_sc_9t
        cls.verify = verify_sc_9t
        cls.model = Path(__file__).resolve().parents[1] / "libs.tech/models/05cmos_model_260210.lib"
        if not shutil.which("ngspice") or not cls.model.is_file():
            raise unittest.SkipTest("canonical ETRI050 model and ngspice required")
        cls.spec = asdict(gen_sc_9t.build_inverter(db.Layout()))
        cls.db = db

    def test_pin_order_does_not_change_actual_inverter_timing(self):
        canonical = self.spec["cdl"]
        reordered = re.sub(r"(?im)^\.subckt\s+INVX1[^\n]*",
                           ".SUBCKT INVX1 VSS Y VDD A", canonical)
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            measurements = []
            for label, circuit in (("canonical", canonical), ("reordered", reordered)):
                netlist = directory / (label + ".spice")
                netlist.write_text(circuit, encoding="utf-8")
                result = self.verify.timing_arcs(
                    netlist, self.spec, directory / label, model_path=self.model)
                self.assertTrue(result["passed"], result)
                measurements.append({
                    (arc["input"], arc["output"], arc["kind"], arc["load_f"], arc["slew_s"]):
                        arc["value"] for arc in result["arcs"]})
        reference, observed = measurements
        self.assertEqual({key[2] for key in reference},
                         {"drise", "dfall", "trans_rise", "trans_fall"})
        self.assertEqual(reference.keys(), observed.keys())
        for key, value in reference.items():
            self.assertTrue(math.isfinite(value) and value >= 0, (key, value))
            self.assertAlmostEqual(observed[key], value,
                                   delta=max(1e-12, abs(value) * 1e-3))

    def test_negative_edge_timing_measures_actual_falling_captures(self):
        import sc9t_sequential
        spec = asdict(sc9t_sequential.build_dffneg(self.db.Layout()))
        # A real output load exposes a clipped final falling-edge transition.
        loaded = re.sub(r"(?im)^(?=\s*\.ends\b)", "CEXTRA Q VSS 100f\n",
                        spec["cdl"], count=1)
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            netlist = directory / "negative.spice"
            netlist.write_text(loaded, encoding="utf-8")
            result = self.verify.timing_arcs(
                netlist, spec, directory / "timing", model_path=self.model)
        self.assertTrue(result["passed"], result)
        delays = [arc for arc in result["arcs"]
                  if arc["kind"] in {"drise", "dfall"}]
        self.assertEqual({arc["kind"] for arc in delays}, {"drise", "dfall"})
        self.assertEqual({arc["timing_type"] for arc in delays}, {"falling_edge"})
        self.assertTrue(all(math.isfinite(arc["value"]) and arc["value"] >= 0
                            for arc in delays))

    def _tristate_fixture(self, directory):
        import gen_sc_9t
        import sc9t_combinational
        layout = self.db.Layout()
        layout.dbu = .001
        specs = [gen_sc_9t.build_inverter(layout)]
        specs += sc9t_combinational.build_cells(layout)
        gen_sc_9t.add_pin_landings(layout, specs)
        gen_sc_9t.publish_pin_metal(layout, specs)
        gds = directory / "generated.gds"
        layout.write(str(gds))
        netlist = directory / "generated.spice"
        netlist.write_text("\n".join(spec.cdl for spec in specs), encoding="utf-8")
        return {spec.name: asdict(spec) for spec in specs}, gds, netlist

    def test_tristate_control_timing_measures_enable_and_disable_for_both_data_bits(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            specs, _gds, netlist = self._tristate_fixture(directory)
            for name in ("TBUFX1", "TBUFX2", "TGX1"):
                with self.subTest(cell=name):
                    result = self.verify.timing_arcs(
                        netlist, specs[name], directory / name, model_path=self.model)
                    self.assertTrue(result["passed"], result)
                    delays = [arc for arc in result["arcs"]
                              if arc.get("timing_type") in
                              {"three_state_enable", "three_state_disable"} and
                              arc["kind"] in {"drise", "dfall"}]
                    expected = {
                        (bit, "three_state_enable" if enabled else "three_state_disable",
                         "drise" if (bool(bit) if enabled else not bit) else "dfall", load)
                        for bit in (0, 1) for enabled in (False, True)
                        for load in (5.0, 10.0, 20.0)}
                    measured = {(arc["condition"]["A"], arc["timing_type"],
                                 arc["kind"], arc["load_f"]) for arc in delays}
                    self.assertEqual(measured, expected)
                    for arc in delays:
                        self.assertTrue(math.isfinite(arc["value"]) and arc["value"] >= 0, arc)

    @unittest.skipUnless(shutil.which("magic"), "Magic unavailable")
    def test_tristate_capacitance_pex_isolation_settles_against_opposite_bias(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            specs, gds, _netlist = self._tristate_fixture(directory)
            pex = directory / "pex"
            result = self.verify.execute([
                Path(__file__).resolve().parents[1] / "libs.tech/magic/run_pex.sh",
                gds, "TBUFX2", pex], directory, "pex")
            self.assertEqual(result["returncode"], 0, result)
            measured = self.verify.functional_simulation(
                pex / "TBUFX2.spice", specs["TBUFX2"], directory / "function",
                model_path=self.model)
            self.assertTrue(measured["passed"], measured)
            for sample in measured["samples"]:
                a, en = sample["stimulus"]["A"], sample["stimulus"]["EN"]
                expected = a if en else 1 - a
                self.assertEqual(sample["expected"], expected)
                if expected:
                    self.assertGreaterEqual(sample["voltage"], 4.8, sample)
                else:
                    self.assertLessEqual(sample["voltage"], .2, sample)

    def test_timing_port_set_mismatch_fails_closed(self):
        cell = {"name": "DFFPOSX1", "ports": ["D", "CLK", "Q", "VDD", "VSS"]}
        deck = "X0 D CLK Q_0 vdd 0 DFFPOSX1\n"
        with self.assertRaises(ValueError):
            self.verify._map_timing_instance_ports(
                deck, cell, ["D", "CLK", "Q", "VDD"])


if __name__ == "__main__":
    unittest.main()
