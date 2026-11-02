"""Real-Magic regressions for electrical pin attachment and junction recognition."""

import json
from pathlib import Path
import shutil
import tempfile
import unittest

import verify_magic_extraction as magic_extraction
from verify_magic_extraction import extract_magic_lvs
from verify_device_extraction import (
    compose_pdiode_pair, flatten_fixture, fragment_interior_lvsd, layer_region,
    shape_region, write_single_layer_variant, parse_spice_number,
)

try:
    import klayout.db as db
except ImportError:
    db = None


ROOT = Path(__file__).resolve().parents[1]
INVERTER = ROOT / "libs.ref/ETRI050_gen_sc_9t/gds/ETRI050_gen_sc_9t.gds"
DIODES = ROOT / "libs.ref/ETRI050/diode-fixtures"
GPIO = ROOT / "libs.ref/ETRI050/ETRI_NSPL_GPIO_250610.gds"
P2RES_CELL = "p2res_CDNS_7560876900511"


def records(netlist, prefix):
    return [line.split() for line in netlist.splitlines()
            if line.upper().startswith(prefix.upper())]


def remove_layer(layout, cell, layer_number):
    layer = layout.find_layer(layer_number, 0)
    if layer is None:
        raise ValueError("source GDS lacks layer %d" % layer_number)
    cell.shapes(layer).clear()
    return layer_number, {"operation": "remove_layer", "layer": layer_number}


def add_phri_over_p2res(layout, cell):
    body = (layer_region(layout, cell, 13) & layer_region(layout, cell, 51) &
            layer_region(layout, cell, 60))
    if body.is_empty():
        raise ValueError("official P2RES lacks a RES/LVSD-qualified POLY2 body")
    layer = layout.layer(21, 0)
    for polygon in body.each_merged():
        cell.shapes(layer).insert(polygon)
    return 21, {"operation": "add_PHRI_over_P2RES_body", "marker_area_dbu2": body.area()}


def open_p2res_contact(layout, cell):
    poly2 = layer_region(layout, cell, 13)
    lvsd = layer_region(layout, cell, 60)
    body = poly2 & layer_region(layout, cell, 51) & lvsd
    terminals = (poly2.interacting(body)) - lvsd
    terminal_regions = list(terminals.each_merged())
    if len(terminal_regions) != 2:
        raise ValueError("official P2RES does not have two terminal regions")
    left_terminal = min(terminal_regions, key=lambda region: region.bbox().left)
    actual_contact = (db.Region(left_terminal) & layer_region(layout, cell, 31) &
                      layer_region(layout, cell, 32))
    if actual_contact.is_empty():
        raise ValueError("left P2RES end has no actual CONT/MET1 contact")
    layer = layout.find_layer(31, 0)
    shapes = cell.shapes(layer)
    remove = [shape for shape in shapes.each()
              if not (shape_region(shape) & actual_contact).is_empty()]
    if not remove:
        raise ValueError("could not identify physical P2RES contact shapes")
    for shape in remove:
        shapes.erase(shape)
    return 31, {"operation": "remove_left_actual_CONT_cut",
                "removed_contact_shapes": len(remove)}


def change_p2res_geometry(layout, cell):
    layer = layout.find_layer(60, 0)
    if layer is None:
        raise ValueError("source GDS lacks LVSD layer")
    original = layer_region(layout, cell, 60)
    box = original.bbox()
    delta = max(1, int(round(0.1 / layout.dbu)))
    if box.width() <= delta:
        raise ValueError("LVSD body is too narrow to mutate safely")
    shapes = cell.shapes(layer)
    shapes.clear()
    shapes.insert(db.Box(box.left + delta, box.bottom, box.right, box.top))
    return 60, {"operation": "shorten_LVSD_body_by_0.1um_at_left_edge",
                "delta_dbu": delta}


def write_labeled_p2res_fixture(path):
    """Add only electrode text to the official leaf's actual contacted ends."""
    layout, cell = flatten_fixture(GPIO, P2RES_CELL)
    poly2 = layer_region(layout, cell, 13)
    lvsd = layer_region(layout, cell, 60)
    body = poly2 & layer_region(layout, cell, 51) & lvsd
    terminals = list((poly2.interacting(body) - lvsd).each_merged())
    terminals.sort(key=lambda polygon: (polygon.bbox().left, polygon.bbox().bottom))
    if len(terminals) != 2:
        raise ValueError("official P2RES needs two physical terminal regions")
    contacts = layer_region(layout, cell, 31) & layer_region(layout, cell, 32)
    for name, terminal in zip(("A", "B"), terminals):
        contact = next(iter((db.Region(terminal) & contacts).each_merged()))
        point = contact.bbox().center()
        if not contact.inside(point):
            raise ValueError("terminal label point is outside its actual contact")
        cell.shapes(layout.layer(42, 0)).insert(db.Text(name, db.Trans(point)))
    isolated = db.Layout()
    isolated.dbu = layout.dbu
    isolated.create_cell(cell.name).copy_tree(cell)
    isolated.write(str(path))



ROOT = Path(__file__).resolve().parents[1]
INVERTER = ROOT / "libs.ref/ETRI050_gen_sc_9t/gds/ETRI050_gen_sc_9t.gds"
DIODES = ROOT / "libs.ref/ETRI050/diode-fixtures"


def records(netlist, prefix):
    return [line.split() for line in netlist.splitlines()
            if line.upper().startswith(prefix.upper())]


@unittest.skipUnless(shutil.which("magic") and db is not None, "requires Magic >= 8.3 and klayout.db")
class MagicExtractionTests(unittest.TestCase):
    def extract(self, gds, cell, out):
        result = extract_magic_lvs(gds, cell, out)
        self.assertTrue(result["passed"], result["errors"])
        return Path(result["native_spice"]).read_text()

    def test_inverter_ports_and_bulk_connectivity_without_spurious_diodes(self):
        with tempfile.TemporaryDirectory(prefix="etri050-magic-inverter-") as temp:
            netlist = self.extract(INVERTER, "INVX1", Path(temp))
            self.assertEqual(set(records(netlist, ".subckt")[0][2:]),
                             {"A", "Y", "VDD", "VSS"})
            mos = records(netlist, "M")
            self.assertEqual(sorted(tuple(device[1:6]) for device in mos),
                             [("Y", "A", "VDD", "VDD", "pmos4"),
                              ("Y", "A", "VSS", "VSS", "nmos4")])
            self.assertEqual(records(netlist, "D"), [])

    @unittest.skipUnless(db is not None and (DIODES / "manifest.json").is_file(),
                         "requires KLayout Python and official diode fixtures")
    def test_marker_qualified_diode_polarity(self):
        manifest = json.loads((DIODES / "manifest.json").read_text())
        with tempfile.TemporaryDirectory(prefix="etri050-magic-diodes-") as temp:
            for fixture in manifest["fixtures"]:
                for marked in (True, False):
                    with self.subTest(diode=fixture["name"], marked=marked):
                        out = Path(temp) / (fixture["name"] + ("_marked" if marked else "_unmarked"))
                        out.mkdir()
                        layout = db.Layout()
                        layout.read(str(DIODES / fixture["path"]))
                        cell = layout.cell(fixture["original_cell"])
                        if not marked:
                            cell.shapes(layout.layer(57, 0)).clear()
                        isolated = db.Layout()
                        isolated.dbu = layout.dbu
                        isolated.create_cell(cell.name).copy_tree(cell)
                        gds = out / "source.gds"
                        isolated.write(str(gds))
                        netlist = self.extract(gds, cell.name, out)
                        self.assertEqual(set(records(netlist, ".subckt")[0][2:]),
                                         {"PLUS", "MINUS"})
                        expected = [["PLUS", "MINUS", fixture["name"][:-2]]] if marked else []
                        self.assertEqual([device[1:4] for device in records(netlist, "D")],
                                         expected)

    @unittest.skipUnless((DIODES / "manifest.json").is_file(), "requires official diode fixtures")
    def test_fragmented_interior_lvsd_keeps_one_complete_native_junction(self):
        manifest = json.loads((DIODES / "manifest.json").read_text())
        with tempfile.TemporaryDirectory(prefix="etri050-magic-lvsd-") as temp:
            for fixture in manifest["fixtures"]:
                with self.subTest(diode=fixture["name"]):
                    out = Path(temp) / fixture["name"]
                    out.mkdir()
                    gds = out / "islands.gds"
                    write_single_layer_variant(DIODES / fixture["path"], fixture["original_cell"],
                                               gds, fragment_interior_lvsd)
                    result = extract_magic_lvs(gds, fixture["original_cell"], out)
                    native = records(Path(result["native_spice"]).read_text(), "D")
                    self.assertEqual([device[1:4] for device in native],
                                     [["PLUS", "MINUS", fixture["name"][:-2]]])
                    annotated = records(Path(result["annotated_spice"]).read_text(), "D")[0]
                    properties = dict(item.split("=", 1) for item in annotated[4:] if "=" in item)
                    self.assertAlmostEqual(parse_spice_number(properties["W"]) * 1e6, 5.0)
                    self.assertAlmostEqual(parse_spice_number(properties["L"]) * 1e6, 20.0)

    @unittest.skipUnless((DIODES / "manifest.json").is_file(), "requires official diode fixtures")
    def test_parallel_diodes_preserve_every_geometry_in_the_provenance_group(self):
        manifest = json.loads((DIODES / "manifest.json").read_text())
        fixture = next(row for row in manifest["fixtures"] if row["name"] == "pdiode10")
        with tempfile.TemporaryDirectory(prefix="etri050-magic-parallel-") as temp:
            out = Path(temp)
            gds = out / "parallel.gds"
            compose_pdiode_pair(DIODES / fixture["path"], fixture["original_cell"], gds, "PARALLEL",
                                ("PLUS", "PLUS"), merge_markers=True,
                                wire_terminals=("PLUS", "MINUS"))
            result = extract_magic_lvs(gds, "PARALLEL", out)
            provenance = json.loads(Path(result["geometry_annotations"]).read_text())
            self.assertEqual(len(provenance["geometry_groups"]), 1)
            group = provenance["geometry_groups"][0]
            self.assertEqual(group["association"], "equivalent_parallel_group")
            layout = db.Layout()
            layout.read(str(gds))
            top = layout.cell("PARALLEL")
            junctions = layer_region(layout, top, 11) & layer_region(layout, top, 15)
            junctions &= layer_region(layout, top, 2) & layer_region(layout, top, 57)
            expected_boxes = set()
            for polygon in junctions.each_merged():
                box = polygon.bbox()
                expected_boxes.add((box.left, box.bottom, box.right, box.top))
            self.assertEqual(len(expected_boxes), 2)
            self.assertEqual({tuple(row["geometry"]["bbox_dbu"]) for row in group["junctions"]},
                             expected_boxes)
            native_names = {row[0] for row in records(Path(result["native_spice"]).read_text(), "D")}
            self.assertEqual(set(group["native_instances"]), native_names)
            self.assertEqual({row["geometry_group"] for row in provenance["annotations"]}, {group["id"]})

    @unittest.skipUnless(GPIO.is_file(), "requires the official GPIO GDS")
    def test_official_p2res_has_native_graph_and_vendor_geometry(self):
        with tempfile.TemporaryDirectory(prefix="etri050-magic-p2res-") as temp:
            out = Path(temp)
            result = extract_magic_lvs(GPIO, P2RES_CELL, out)
            self.assertTrue(result["passed"], result["errors"])
            self.assertEqual(result["native_p2res_count"], 1)

            native_path = Path(result["native_spice"])
            native = native_path.read_text()
            native_resistors = magic_extraction._resistor_records_from_spice(native)
            self.assertEqual(len(native_resistors), 1)
            self.assertNotEqual(native_resistors[0]["nodes"][0].casefold(),
                                native_resistors[0]["nodes"][1].casefold())
            ext = magic_extraction._parse_ext(native_path.with_suffix(".ext"))
            ext_resistors = [row for row in ext["records"] if row["model_class"] == "P2RES"]
            self.assertEqual(len(ext_resistors), 1)
            self.assertEqual(ext_resistors[0]["model"], "P2RES")
            aliases = magic_extraction._NodeAliases(ext["merges"])
            ext_nodes = {aliases.find(node) for node in ext_resistors[0]["node_names"]}
            spice_nodes = [aliases.find(node) for node in native_resistors[0]["nodes"]]
            self.assertTrue(all(node in ext_nodes for node in spice_nodes))
            self.assertNotEqual(spice_nodes[0], spice_nodes[1])

            layout, cell = flatten_fixture(GPIO, P2RES_CELL)
            expected = {"W": 2.0 * 1e-6, "L": 10.0 * 1e-6}
            body = (layer_region(layout, cell, 13) & layer_region(layout, cell, 51) &
                    layer_region(layout, cell, 60))
            terminals = (layer_region(layout, cell, 13).interacting(body) -
                         layer_region(layout, cell, 60))
            terminal_regions = list(terminals.each_merged())
            self.assertEqual(len(terminal_regions), 2)
            contacts = layer_region(layout, cell, 31) & layer_region(layout, cell, 32)
            contact_regions = [db.Region(region) & contacts for region in terminal_regions]
            self.assertTrue(all(not region.is_empty() for region in contact_regions))
            self.assertAlmostEqual(125.0 * expected["L"] / expected["W"], 625.0,
                                   places=12)

            provenance = json.loads(Path(result["geometry_annotations"]).read_text())
            annotation = provenance["p2res_annotations"][0]
            self.assertEqual(annotation["properties_SI_m"], expected)
            self.assertEqual(annotation["native_model"], "P2RES")
            self.assertEqual(len(annotation["native_terminals"]), 2)
            self.assertIn(annotation["geometry_group"],
                          {group["id"] for group in provenance["p2res_geometry_groups"]})

            annotated = magic_extraction._resistor_records_from_spice(
                Path(result["annotated_spice"]).read_text())
            self.assertEqual(len(annotated), 1)
            self.assertEqual(parse_spice_number(annotated[0]["params"]["W"]), expected["W"])
            self.assertEqual(parse_spice_number(annotated[0]["params"]["L"]), expected["L"])

    @unittest.skipUnless(GPIO.is_file(), "requires the official GPIO GDS")
    def test_p2res_marker_gating_and_contact_open_rejection(self):
        cases = (
            ("without_res", lambda layout, cell: remove_layer(layout, cell, 51), 0),
            ("without_lvsd", lambda layout, cell: remove_layer(layout, cell, 60), 0),
            ("high_res_marked", add_phri_over_p2res, 1),
        )
        with tempfile.TemporaryDirectory(prefix="etri050-magic-p2res-gates-") as temp:
            root = Path(temp)
            for name, mutation, expected_high_res in cases:
                with self.subTest(case=name):
                    gds = root / (name + ".gds")
                    out = root / name
                    write_single_layer_variant(GPIO, P2RES_CELL, gds, mutation)
                    result = extract_magic_lvs(gds, P2RES_CELL, out)
                    self.assertTrue(result["passed"], result["errors"])
                    self.assertEqual(result["native_p2res_count"], 0)
                    ext = magic_extraction._parse_ext(Path(result["native_spice"]).with_suffix(".ext"))
                    models = [row["model_class"] for row in ext["records"]]
                    self.assertNotIn("P2RES", models)
                    self.assertEqual(models.count("P2HRES"), expected_high_res)

            open_gds = root / "contact_open.gds"
            open_out = root / "contact_open"
            write_single_layer_variant(GPIO, P2RES_CELL, open_gds, open_p2res_contact)
            with self.assertRaisesRegex(magic_extraction.MagicExtractionError,
                                        "lacks a physical CONT-to-MET1 contact"):
                extract_magic_lvs(open_gds, P2RES_CELL, open_out)

    @unittest.skipUnless(shutil.which("netgen"), "requires the Netgen runtime")
    @unittest.skipUnless(GPIO.is_file(), "requires the official GPIO GDS")
    def test_p2res_metal1_ports_match_and_changed_geometry_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="etri050-magic-p2res-geometry-") as temp:
            root = Path(temp)
            gds = root / "labeled.gds"
            write_labeled_p2res_fixture(gds)
            reference = root / "reference.spice"
            reference.write_text(
                ".subckt %s A B\nRREF A B P2RES W=2u L=10u M=1\n.ends %s\n" %
                (P2RES_CELL, P2RES_CELL), encoding="utf-8")
            matched = extract_magic_lvs(gds, P2RES_CELL, root / "positive", circuit=reference)
            self.assertTrue(matched["passed"], matched["errors"])
            native = Path(matched["native_spice"]).read_text()
            self.assertEqual(set(records(native, ".subckt")[0][2:]), {"A", "B"})
            self.assertEqual(set(magic_extraction._resistor_records_from_spice(native)[0]["nodes"]),
                             {"A", "B"})
            changed = root / "wrong_geometry.gds"
            write_single_layer_variant(gds, P2RES_CELL, changed, change_p2res_geometry)
            result = extract_magic_lvs(changed, P2RES_CELL, root / "negative",
                                       circuit=reference, expected_match=False)
            self.assertTrue(result["passed"], result["errors"])
            self.assertEqual(result["netgen"]["status"], "MISMATCH")
            self.assertEqual(result["netgen"]["netgen_status"], "MISMATCH")

    def test_wide_short_p2res_measures_terminal_facing_width(self):
        with tempfile.TemporaryDirectory(prefix="etri050-magic-wide-p2res-") as temp:
            root = Path(temp)
            layout = db.Layout()
            layout.dbu = 0.001
            top = layout.create_cell("WIDE_RES")
            top.shapes(layout.layer(13, 0)).insert(db.Box(0, 0, 4000, 10000))
            for layer in (51, 60):
                top.shapes(layout.layer(layer, 0)).insert(db.Box(1000, 0, 3000, 10000))
            for name, x in (("A", 500), ("B", 3500)):
                top.shapes(layout.layer(31, 0)).insert(db.Box(x - 300, 4700, x + 300, 5300))
                top.shapes(layout.layer(32, 0)).insert(db.Box(x - 500, 4500, x + 500, 5500))
                top.shapes(layout.layer(42, 0)).insert(db.Text(name, db.Trans(x, 5000)))
            gds = root / "wide.gds"
            layout.write(str(gds))
            result = extract_magic_lvs(gds, top.name, root / "extracted")
            native = magic_extraction._resistor_records_from_spice(Path(result["native_spice"]).read_text())
            self.assertEqual(set(native[0]["nodes"]), {"A", "B"})
            self.assertEqual(parse_spice_number(native[0]["params"]["W"]), 10.0 * 1e-6)
            self.assertEqual(parse_spice_number(native[0]["params"]["L"]), 2.0 * 1e-6)
            provenance = json.loads(Path(result["geometry_annotations"]).read_text())
            self.assertEqual(provenance["p2res_annotations"][0]["nominal_resistance_ohm"], 25.0)


if __name__ == "__main__":
    unittest.main()
