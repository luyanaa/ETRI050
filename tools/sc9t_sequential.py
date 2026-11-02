"""Native single-height sequential 9T cells."""
from sc9t_geometry import frame, rect, polygon, contact, pin, db


_DFF_WIDTH = 44.8
_DFF_GATES = (10.0, 14.0, 18.0, 22.0, 26.0, 30.0, 34.0, 38.0)
_DFF_NODES = (8.2, 12.0, 16.0, 20.0, 24.0, 28.0, 32.0, 36.0, 40.0)


def _via1(layout, cell, x, y):
    rect(layout, cell, "VIA1", x - 0.4, y - 0.4, x + 0.4, y + 0.4)
    rect(layout, cell, "MET1", x - 1.0, y - 1.0, x + 1.0, y + 1.0)
    rect(layout, cell, "MET2", x - 1.0, y - 1.0, x + 1.0, y + 1.0)


def _via2(layout, cell, x, y):
    rect(layout, cell, "VIA2", x - 0.4, y - 0.4, x + 0.4, y + 0.4)
    rect(layout, cell, "MET2", x - 1.0, y - 1.0, x + 1.0, y + 1.0)
    rect(layout, cell, "MET3", x - 1.0, y - 1.0, x + 1.0, y + 1.0)


def _signal_spine(layout, cell, x):
    contact(layout, cell, x, 3.4, metal=False)
    contact(layout, cell, x, 20.0, metal=False)
    rect(layout, cell, "MET1", x - 0.9, 2.5, x + 0.9, 6.4)
    rect(layout, cell, "MET1", x - 1.0, 4.4, x + 1.0, 6.4)
    _via1(layout, cell, x, 5.4)
    rect(layout, cell, "MET2", x - 1.0, 4.4, x + 1.0, 8.6)
    _via2(layout, cell, x, 7.6)

    if x in (24.0, 40.0):
        rect(layout, cell, "MET1", x - 0.9, 16.0, x + 0.9, 23.0)
    rect(layout, cell, "MET1", x - 0.9, 19.1, x + 0.9, 23.0)
    rect(layout, cell, "MET1", x - 1.0, 20.6, x + 1.0, 22.6)
    _via1(layout, cell, x, 21.6)
    rect(layout, cell, "MET2", x - 1.0, 20.6, x + 1.0, 24.2)
    _via2(layout, cell, x, 23.2)
    rect(layout, cell, "MET3", x - 1.0, 5.8, x + (2.0 if x == 40.0 else 1.0), 24.2)


def _clock_contact(layout, cell, gate_x, contact_x, contact_y, via_x, via_y):
    contact(layout, cell, contact_x, contact_y, metal=False)
    rect(layout, cell, "MET1", contact_x - 0.9, contact_y - 0.9,
         contact_x + 0.9, contact_y + 0.9)
    rect(layout, cell, "POLY1", contact_x - 0.8, contact_y - 0.8,
         contact_x + 0.8, contact_y + 0.8)
    if contact_y > 15.0:
        rect(layout, cell, "POLY1", gate_x - 0.25, contact_y - 0.25,
             gate_x + 0.25, 18.1)
    elif contact_y > 9.65:
        rect(layout, cell, "POLY1", gate_x - 0.25, 9.4,
             gate_x + 0.25, contact_y + 0.25)
    if abs(contact_x - gate_x) > 1e-9:
        polygon(layout, cell, "POLY1", [
            (min(gate_x, contact_x) - 0.25, contact_y - 0.25),
            (max(gate_x, contact_x) + 0.25, contact_y - 0.25),
            (max(gate_x, contact_x) + 0.25, contact_y + 0.25),
            (min(gate_x, contact_x) - 0.25, contact_y + 0.25)])
    if abs(contact_x - via_x) > 1e-9:
        rect(layout, cell, "MET1", min(contact_x, via_x) - 0.4,
             contact_y - 0.4, max(contact_x, via_x) + 0.4,
             contact_y + 0.4)
    rect(layout, cell, "MET1", via_x - 0.4, min(contact_y, via_y),
         via_x + 0.4, max(contact_y, via_y))
    _via1(layout, cell, via_x, via_y)


def _internal_gate_contact(layout, cell, gate_x, contact_x, contact_y):
    contact(layout, cell, contact_x, contact_y, metal=False)
    rect(layout, cell, "MET1", contact_x - 0.9, contact_y - 0.9,
         contact_x + 0.9, contact_y + 0.9)
    if abs(contact_x - gate_x) > 1e-9:
        polygon(layout, cell, "POLY1", [
            (min(gate_x, contact_x) - 0.25, contact_y - 0.25),
            (max(gate_x, contact_x) + 0.25, contact_y - 0.25),
            (max(gate_x, contact_x) + 0.25, contact_y + 0.25),
            (min(gate_x, contact_x) - 0.25, contact_y + 0.25)])
    rect(layout, cell, "POLY1", contact_x - 0.8, contact_y - 0.8,
         contact_x + 0.8, contact_y + 0.8)


def _clock_prefix(layout, cell, spec, external_y, inverted_y, pin_name="CLK"):
    rect(layout, cell, "ACT", 0.7, 1.9, 5.7, 4.9)
    rect(layout, cell, "ACT", 0.7, 18.1, 5.7, 24.1)
    rect(layout, cell, "NSD", -0.3, 1.4, 6.7, 5.4)
    rect(layout, cell, "PSD", -0.3, 17.6, 6.7, 24.6)
    polygon(layout, cell, "POLY1", [
        (2.95, 1.4), (2.95, 12.0), (0.9, 12.0), (0.9, 13.6),
        (2.95, 13.6), (2.95, 24.6), (3.45, 24.6), (3.45, 1.4)])
    contact(layout, cell, 1.7, 12.8, metal=False)
    for x in (1.85, 4.9):
        for y in (2.8, 4.0, 18.9, 20.1, 21.3):
            contact(layout, cell, x, y, metal=False)
    rect(layout, cell, "MET1", 0.95, 18.0, 2.75, 26.0)
    rect(layout, cell, "MET1", 0.95, 1.0, 2.75, 4.9)
    rect(layout, cell, "MET1", 4.0, 1.9, 5.8, 22.4)
    pin(layout, cell, spec, pin_name, "INPUT", "MET1",
        [(0.6, 9.9, 2.6, 13.7)])
    _via1(layout, cell, 1.6, external_y)
    _via1(layout, cell, 4.8, inverted_y)


def _native_dff(layout, name, positive):
    width = _DFF_WIDTH
    cell, spec = frame(layout, name, width, target_width=width)
    _clock_prefix(layout, cell, spec, 10.8 if positive else 14.2,
                  14.0 if positive else 10.8)

    rect(layout, cell, "ACT", 7.0, 1.9, 41.2, 4.9)
    rect(layout, cell, "ACT", 7.0, 18.1, 41.2, 24.1)
    rect(layout, cell, "NSD", 6.5, 1.4, 41.7, 5.4)
    rect(layout, cell, "PSD", 6.5, 17.6, 41.7, 24.6)
    for gate_x in _DFF_GATES:
        if gate_x in (18.0, 22.0, 34.0, 38.0):
            polygon(layout, cell, "POLY1", [
                (gate_x - 0.25, 1.4), (gate_x + 0.25, 1.4),
                (gate_x + 0.25, 24.6), (gate_x - 0.25, 24.6)])
        else:
            polygon(layout, cell, "POLY1", [
                (gate_x - 0.25, 1.4), (gate_x + 0.25, 1.4),
                (gate_x + 0.25, 9.65), (gate_x - 0.25, 9.65)])
            polygon(layout, cell, "POLY1", [
                (gate_x - 0.25, 18.1), (gate_x + 0.25, 18.1),
                (gate_x + 0.25, 24.6), (gate_x - 0.25, 24.6)])

    for node_x in _DFF_NODES:
        if node_x not in (20.0, 36.0):
            _signal_spine(layout, cell, node_x)
        else:
            contact(layout, cell, node_x, 3.4, metal=False)
            contact(layout, cell, node_x, 20.0, metal=False)
            rect(layout, cell, "MET1", node_x - 0.9, -1.0,
                 node_x + 0.9, 4.3)
            rect(layout, cell, "MET1", node_x - 0.9, 19.1,
                 node_x + 0.9, 28.0)

    rect(layout, cell, "MET2", 0.6, 9.8, width - 0.6, 11.8)
    rect(layout, cell, "MET2", 0.6, 13.0, width - 0.6, 15.0)

    _clock_contact(layout, cell, 10.0, 10.4, 12.4, 9.9, 14.0)
    _clock_contact(layout, cell, 14.0, 16.2, 12.4, 16.2, 10.8)
    _clock_contact(layout, cell, 26.0, 25.0, 12.4, 25.0, 10.8)
    _clock_contact(layout, cell, 30.0, 31.0, 12.4, 31.0, 14.0)
    _clock_contact(layout, cell, 10.0, 9.7, 16.8, 7.6, 10.8)
    _clock_contact(layout, cell, 14.0, 12.3, 16.8, 13.1, 14.0)
    _clock_contact(layout, cell, 26.0, 27.7, 15.6, 27.7, 14.0)
    _clock_contact(layout, cell, 30.0, 30.4, 16.8, 34.0, 10.8)

    _internal_gate_contact(layout, cell, 22.0, 21.0, 6.6)
    _internal_gate_contact(layout, cell, 38.0, 37.0, 6.6)
    _internal_gate_contact(layout, cell, 18.0, 18.0, 16.4)
    _internal_gate_contact(layout, cell, 34.0, 36.3, 16.4)
    rect(layout, cell, "MET1", 11.1, 7.2, 21.9, 8.0)
    rect(layout, cell, "MET1", 27.1, 7.2, 37.9, 8.0)
    rect(layout, cell, "MET1", 18.0, 16.0, 24.9, 16.8)
    rect(layout, cell, "MET1", 36.3, 16.0, 40.9, 16.8)
    rect(layout, cell, "MET1", 11.1, 4.3, 12.9, 8.0)
    rect(layout, cell, "MET1", 27.1, 4.3, 28.9, 8.0)

    pin(layout, cell, spec, "D", "INPUT", "MET3",
        [(7.2, 10.0, 9.2, 13.7)])
    pin(layout, cell, spec, "Q", "OUTPUT", "MET3",
        [(39.0, 10.0, 42.0, 13.7)])
    spec.pins = {pin_name: spec.pins[pin_name]
                 for pin_name in ("D", "CLK", "Q", "VDD", "VSS")}

    master_e, master_eb = ("CLKB", "CLK") if positive else ("CLK", "CLKB")
    slave_e, slave_eb = ("CLK", "CLKB") if positive else ("CLKB", "CLK")
    devices = [
        ("MNCLK", "CLKB", "CLK", "VSS", "VSS", "nmos4", 3),
        ("MPCLK", "CLKB", "CLK", "VDD", "VDD", "pmos4", 6),
    ]
    for stage, data_in, data_out, e, eb in (
            ("M", "D", "M", master_e, master_eb),
            ("S", "M", "Q", slave_e, slave_eb)):
        x, z = "X" + stage, "Z" + stage
        devices.extend([
            ("MN%sIN" % stage, x, e, data_in, "VSS", "nmos4", 3),
            ("MP%sIN" % stage, x, eb, data_in, "VDD", "pmos4", 6),
            ("MN%sFB" % stage, x, eb, z, "VSS", "nmos4", 3),
            ("MP%sFB" % stage, x, e, z, "VDD", "pmos4", 6),
            ("MN%sZ" % stage, z, data_out, "VSS", "VSS", "nmos4", 3),
            ("MP%sZ" % stage, z, data_out, "VDD", "VDD", "pmos4", 6),
            ("MN%sOUT" % stage, data_out, x, "VSS", "VSS", "nmos4", 3),
            ("MP%sOUT" % stage, data_out, x, "VDD", "VDD", "pmos4", 6),
        ])
    edge = "posedge" if positive else "negedge"
    spec.verilog = ("module %s(input D, input CLK, output reg Q); "
                    "always @(%s CLK) Q <= D; endmodule\n" % (name, edge))
    cdl = [".SUBCKT %s D CLK Q VDD VSS" % name]
    for device, drain, gate, source, bulk, model, width_um in devices:
        cdl.append("%s %s %s %s %s %s W=%du L=0.5u" %
                   (device, drain, gate, source, bulk, model, width_um))
    cdl.append(".ENDS %s" % name)
    spec.cdl = "\n".join(cdl) + "\n"
    spec.notes = [
        "Native 18-MOS static DFF: one 3/6um clock inverter and two "
        "complementary-enable 8-MOS inverting-output latches.",
        "The two latch inversions cancel at external Q; the master output "
        "diffusion is shared directly with the slave input diffusion.",
    ]
    return spec


def build_dffpos(layout):
    return _native_dff(layout, "DFFPOSX1", True)


def build_dffneg(layout):
    return _native_dff(layout, "DFFNEGX1", False)


def _plain_latch_core(layout, cell, spec, offset, width):
    rect(layout, cell, "ACT", offset + 7.0, 1.9, offset + 25.2, 4.9)
    rect(layout, cell, "ACT", offset + 7.0, 18.1, offset + 25.2, 24.1)
    rect(layout, cell, "NSD", offset + 6.5, 1.4, offset + 25.7, 5.4)
    rect(layout, cell, "PSD", offset + 6.5, 17.6, offset + 25.7, 24.6)
    for gate_x in (10.0, 14.0, 18.0, 22.0):
        gate_x += offset
        if gate_x in (offset + 18.0, offset + 22.0):
            polygon(layout, cell, "POLY1", [
                (gate_x - 0.25, 1.4), (gate_x + 0.25, 1.4),
                (gate_x + 0.25, 24.6), (gate_x - 0.25, 24.6)])
        else:
            polygon(layout, cell, "POLY1", [
                (gate_x - 0.25, 1.4), (gate_x + 0.25, 1.4),
                (gate_x + 0.25, 9.65), (gate_x - 0.25, 9.65)])
            polygon(layout, cell, "POLY1", [
                (gate_x - 0.25, 18.1), (gate_x + 0.25, 18.1),
                (gate_x + 0.25, 24.6), (gate_x - 0.25, 24.6)])

    for node_x in (8.2, 12.0, 16.0, 20.0, 24.0):
        node_x += offset
        if node_x == offset + 20.0:
            contact(layout, cell, node_x, 3.4, metal=False)
            contact(layout, cell, node_x, 20.0, metal=False)
            rect(layout, cell, "MET1", node_x - 0.9, -1.0,
                 node_x + 0.9, 4.3)
            rect(layout, cell, "MET1", node_x - 0.9, 19.1,
                 node_x + 0.9, 28.0)
        else:
            _signal_spine(layout, cell, node_x)

    rect(layout, cell, "MET2", offset + 0.6, 9.8, width - 0.6, 11.8)
    rect(layout, cell, "MET2", offset + 0.6, 13.0, width - 0.6, 15.0)

    _clock_contact(layout, cell, offset + 10.0, offset + 10.4, 12.4,
                   offset + 9.9, 14.0)
    _clock_contact(layout, cell, offset + 14.0, offset + 16.2, 12.4,
                   offset + 16.2, 10.8)
    _clock_contact(layout, cell, offset + 10.0, offset + 9.7, 16.8,
                   offset + 7.6, 10.8)
    _clock_contact(layout, cell, offset + 14.0, offset + 12.3, 16.8,
                   offset + 13.1, 14.0)

    _internal_gate_contact(layout, cell, offset + 18.0, offset + 18.0, 16.4)
    _internal_gate_contact(layout, cell, offset + 22.0, offset + 21.0, 6.6)
    rect(layout, cell, "MET1", offset + 11.1, 7.2, offset + 21.9, 8.0)
    rect(layout, cell, "MET1", offset + 18.0, 16.0, offset + 24.9, 16.8)
    rect(layout, cell, "MET1", offset + 11.1, 4.3, offset + 12.9, 8.0)

    pin(layout, cell, spec, "D", "INPUT", "MET3",
        [(offset + 7.2, 10.0, offset + (10.0 if offset else 9.2), 13.7)])
    pin(layout, cell, spec, "Q", "OUTPUT", "MET3",
        [(offset + 15.0, 10.0, offset + 18.0, 13.7)])


def _plain_leaf_core(layout, source, target):
    existing = layout.cell(target)
    if existing is not None:
        return existing
    original = layout.cell(source)
    core = layout.create_cell(target)
    for layer_index in layout.layer_indexes():
        if layout.get_info(layer_index).layer in (42, 44, 46, 235):
            continue
        for shape in original.shapes(layer_index).each():
            if shape.is_box():
                core.shapes(layer_index).insert(shape.box)
            elif shape.is_polygon():
                core.shapes(layer_index).insert(shape.polygon)
    return core


def _plain_dual_enable_decoder(layout, cell, spec):
    inv = _plain_leaf_core(layout, "INVX1", "_PLAIN_INVX1_CORE")
    nand = _plain_leaf_core(layout, "NAND2X1", "_PLAIN_NAND2X1_CORE")
    for core, x in ((inv, 0.0), (nand, 6.4), (inv, 16.0)):
        cell.insert(db.CellInstArray(core.cell_index(),
                                     db.Trans(round(x * 1000), 0)))
    cell.flatten(-1)

    pin(layout, cell, spec, "ENB", "INPUT", "MET1",
        [(0.6, 9.9, 2.6, 13.7)])
    pin(layout, cell, spec, "EN", "INPUT", "MET1",
        [(13.4, 9.9, 15.4, 13.7)])
    rect(layout, cell, "MET1", 4.8, 11.4, 8.0, 12.2)
    _via1(layout, cell, 11.2, 12.0)
    rect(layout, cell, "MET2", 11.2, 10.8, 17.6, 12.0)
    _via1(layout, cell, 17.6, 11.0)
    _via1(layout, cell, 21.0, 14.0)


def _plain_latch(layout, name, dual_enable):
    width = 44.8 if dual_enable else 28.8
    offset = 16.0 if dual_enable else 0.0
    cell, spec = frame(layout, name, width, target_width=width)
    if dual_enable:
        _plain_dual_enable_decoder(layout, cell, spec)
    else:
        _clock_prefix(layout, cell, spec, 14.2, 10.8, pin_name="EN")

    _plain_latch_core(layout, cell, spec, offset, width)
    if dual_enable:
        spec.pins = {name: spec.pins[name]
                     for name in ("D", "EN", "ENB", "Q", "VDD", "VSS")}
        gate_enable, gate_enable_bar = "E", "EB"
        decoder = [
            ("MNENB", "ENBN", "ENB", "VSS", "VSS", "nmos4", 3),
            ("MPENB", "ENBN", "ENB", "VDD", "VDD", "pmos4", 6),
            ("MNDEC0", "ND", "EN", "VSS", "VSS", "nmos4", 6),
            ("MNDEC1", "EB", "ENBN", "ND", "VSS", "nmos4", 6),
            ("MPDEC0", "EB", "EN", "VDD", "VDD", "pmos4", 6),
            ("MPDEC1", "EB", "ENBN", "VDD", "VDD", "pmos4", 6),
            ("MNE", "E", "EB", "VSS", "VSS", "nmos4", 3),
            ("MPE", "E", "EB", "VDD", "VDD", "pmos4", 6),
        ]
    else:
        spec.pins = {name: spec.pins[name]
                     for name in ("D", "EN", "Q", "VDD", "VSS")}
        gate_enable, gate_enable_bar = "EN", "ENB"
        decoder = [
            ("MNENB", "ENB", "EN", "VSS", "VSS", "nmos4", 3),
            ("MPENB", "ENB", "EN", "VDD", "VDD", "pmos4", 6),
        ]

    devices = decoder + [
        ("MNIN", "X", gate_enable, "D", "VSS", "nmos4", 3),
        ("MPIN", "X", gate_enable_bar, "D", "VDD", "pmos4", 6),
        ("MNFB", "X", gate_enable_bar, "Q", "VSS", "nmos4", 3),
        ("MPFB", "X", gate_enable, "Q", "VDD", "pmos4", 6),
        ("MNQB", "QB", "X", "VSS", "VSS", "nmos4", 3),
        ("MPQB", "QB", "X", "VDD", "VDD", "pmos4", 6),
        ("MNQ", "Q", "QB", "VSS", "VSS", "nmos4", 3),
        ("MPQ", "Q", "QB", "VDD", "VDD", "pmos4", 6),
    ]
    cdl = [".SUBCKT %s %s" % (name, " ".join(spec.pins))]
    for device, drain, gate, source, bulk, model, device_width in devices:
        cdl.append("%s %s %s %s %s %s W=%du L=0.5u" %
                   (device, drain, gate, source, bulk, model, device_width))
    cdl.append(".ENDS %s" % name)
    spec.cdl = "\n".join(cdl) + "\n"
    if dual_enable:
        spec.verilog = (
            "module LATCHX1(input D, input EN, input ENB, output reg Q); "
            "always @* begin if (EN && !ENB) Q = D; end endmodule\n")
        spec.notes = [
            "Native 8-MOS noninverting transmission-gate latch with static "
            "E/EB decode from EN and ENB.",
            "Only E=EN & !ENB opens the input gate; all other stable enable "
            "combinations close the input and enable positive feedback.",
        ]
    else:
        spec.verilog = (
            "module LATCHNAND1(input D, input EN, output reg Q); "
            "always @* begin if (EN) Q = D; end endmodule\n")
        spec.notes = [
            "Native 8-MOS noninverting transmission-gate latch with a local "
            "EN inverter and complementary static feedback.",
        ]
    return spec


def build_latch(layout):
    return _plain_latch(layout, "LATCHX1", True)


def build_latchnand(layout):
    return _plain_latch(layout, "LATCHNAND1", False)


def _sr_node_spine(layout, cell, x, bottom_y=7.6):
    """Join only the aligned D/X/Q diffusion nodes and expose them on MET3."""
    contact(layout, cell, x, 3.4, metal=False)
    rect(layout, cell, "MET1", x - 0.9, 2.5, x + 0.9, 5.4)
    _via1(layout, cell, x, 5.0)
    rect(layout, cell, "MET2", x - 1.0, 3.4, x + 1.0, bottom_y + 1.0)
    _via2(layout, cell, x, bottom_y)

    contact(layout, cell, x, 20.0, metal=False)
    rect(layout, cell, "MET1", x - 0.9, 19.1, x + 0.9, 21.6)
    _via1(layout, cell, x, 21.6)
    rect(layout, cell, "MET2", x - 1.0, 20.6, x + 1.0, 24.2)
    _via2(layout, cell, x, 23.2)
    rect(layout, cell, "MET3", x - 1.0, bottom_y - 1.0, x + 1.0, 24.2)


def _sr_gate_route(layout, cell, gate_x, contact_x, contact_y, via_x, via_y):
    _internal_gate_contact(layout, cell, gate_x, contact_x, contact_y)
    rect(layout, cell, "MET1",
         min(contact_x, via_x) - 0.5, contact_y - 0.5,
         max(contact_x, via_x) + 0.5, contact_y + 0.5)
    rect(layout, cell, "MET1", via_x - 0.5,
         min(contact_y, via_y), via_x + 0.5, max(contact_y, via_y))
    _via1(layout, cell, via_x, via_y)


def _sr_clock_contact(layout, cell, gate_x, contact_x, contact_y,
                      via_x, via_y, branch_x):
    contact(layout, cell, contact_x, contact_y, metal=False)
    rect(layout, cell, "MET1", contact_x - 0.9, contact_y - 0.9,
         contact_x + 0.9, contact_y + 0.9)
    rect(layout, cell, "POLY1", contact_x - 0.8, contact_y - 0.8,
         contact_x + 0.8, contact_y + 0.8)
    rect(layout, cell, "POLY1", gate_x - 0.25, contact_y - 0.25,
         gate_x + 0.25, 18.1)
    if abs(contact_x - gate_x) > 1e-9:
        polygon(layout, cell, "POLY1", [
            (min(gate_x, contact_x) - 0.25, contact_y - 0.25),
            (max(gate_x, contact_x) + 0.25, contact_y - 0.25),
            (max(gate_x, contact_x) + 0.25, contact_y + 0.25),
            (min(gate_x, contact_x) - 0.25, contact_y + 0.25)])
    rect(layout, cell, "MET1", min(contact_x, branch_x) - 0.4,
         contact_y - 0.4, max(contact_x, branch_x) + 0.4,
         contact_y + 0.4)
    rect(layout, cell, "MET1", branch_x - 0.4,
         min(contact_y, via_y), branch_x + 0.4, max(contact_y, via_y))
    _via1(layout, cell, via_x, via_y)


def _sr_core_geometry(layout, cell, offset, enable_y, enable_b_y):
    """Draw one 12-MOS native SR core with the TG/NAND n-active step."""
    rect(layout, cell, "ACT", offset + 7.0, 1.9, offset + 17.6, 4.9)
    rect(layout, cell, "ACT", offset + 17.6, 1.9, offset + 36.0, 7.9)
    rect(layout, cell, "ACT", offset + 7.0, 18.3, offset + 24.5, 24.3)
    rect(layout, cell, "ACT", offset + 25.5, 18.3, offset + 36.0, 24.3)
    rect(layout, cell, "NSD", offset + 6.5, 1.4, offset + 36.5, 8.4)
    rect(layout, cell, "PSD", offset + 6.5, 17.8, offset + 36.5, 24.8)

    for gate_x in (10.0, 14.0):
        polygon(layout, cell, "POLY1", [
            (offset + gate_x - 0.25, 1.4),
            (offset + gate_x + 0.25, 1.4),
            (offset + gate_x + 0.25, 12.8),
            (offset + gate_x - 0.25, 12.8)])
        polygon(layout, cell, "POLY1", [
            (offset + gate_x - 0.25, 14.6),
            (offset + gate_x + 0.25, 14.6),
            (offset + gate_x + 0.25, 24.8),
            (offset + gate_x - 0.25, 24.8)])
    for gate_x in (18.0, 22.0, 28.5, 32.5):
        polygon(layout, cell, "POLY1", [
            (offset + gate_x - 0.25, 1.4),
            (offset + gate_x + 0.25, 1.4),
            (offset + gate_x + 0.25, 24.8),
            (offset + gate_x - 0.25, 24.8)])

    _sr_node_spine(layout, cell, offset + 8.0)
    _sr_node_spine(layout, cell, offset + 12.0)
    _sr_node_spine(layout, cell, offset + 16.0, bottom_y=7.4)

    # Bottom N path is D-X-Q-N2-VSS-N1-QB. The middle N2/N1
    # diffusions are not tied to the vertically-diverged P path.
    contact(layout, cell, offset + 25.25, 3.4)
    rect(layout, cell, "MET1", offset + 24.85, 0.5,
         offset + 25.65, 4.3)

    # The P path is Q-VDD-Q, a diffusion break, then VDD-QB-VDD.
    for node_x in (19.5, 26.3, 34.5):
        contact(layout, cell, offset + node_x, 20.0)
        rect(layout, cell, "MET1", offset + node_x - 0.4, 19.1,
             offset + node_x + 0.4, 27.0)

    contact(layout, cell, offset + 23.7, 20.0)
    _via1(layout, cell, offset + 22.4, 20.0)
    rect(layout, cell, "MET2", offset + 15.0, 19.1,
         offset + 24.8, 20.1)
    rect(layout, cell, "MET2", offset + 15.6, 19.6,
         offset + 16.4, 20.6)
    _via2(layout, cell, offset + 16.0, 19.6)

    # QB is the N-path end diffusion and the P-path middle diffusion.
    contact(layout, cell, offset + 30.9, 20.0)
    rect(layout, cell, "MET1", offset + 30.9, 8.0,
         offset + 31.9, 20.0)
    rect(layout, cell, "MET1", offset + 30.4, 19.5,
         offset + 31.9, 20.5)
    _via1(layout, cell, offset + 31.4, 8.0)
    contact(layout, cell, offset + 33.8, 3.0)
    rect(layout, cell, "MET1", offset + 33.3, 3.0,
         offset + 34.3, 5.5)
    rect(layout, cell, "MET1", offset + 30.9, 5.0,
         offset + 34.3, 6.0)
    rect(layout, cell, "MET1", offset + 30.9, 5.5,
         offset + 31.9, 8.0)
    _internal_gate_contact(layout, cell, offset + 18.0,
                           offset + 19.0, 9.6)
    rect(layout, cell, "MET1", offset + 18.5, 9.1,
         offset + 19.9, 10.1)
    rect(layout, cell, "MET1", offset + 18.9, 8.0,
         offset + 19.9, 9.6)
    _via1(layout, cell, offset + 19.4, 8.0)
    rect(layout, cell, "MET2", offset + 18.4, 7.5,
         offset + 32.4, 8.5)

    # X reaches the final NAND gate on a wide MET3 bus below the Q spine.
    rect(layout, cell, "MET3", offset + 11.0, 4.6,
         offset + 13.0, 24.2)
    _internal_gate_contact(layout, cell, offset + 32.5,
                           offset + 35.4, 10.8)
    rect(layout, cell, "MET1", offset + 34.9, 10.3,
         offset + 35.9, 11.3)
    rect(layout, cell, "MET1", offset + 34.5, 8.0,
         offset + 35.5, 10.8)
    _via1(layout, cell, offset + 35.0, 8.0)
    rect(layout, cell, "MET2", offset + 34.5, 4.0,
         offset + 35.5, 8.0)
    _via2(layout, cell, offset + 35.0, 4.0)
    rect(layout, cell, "MET3", offset + 11.0, 3.2,
         offset + 35.0, 4.8)

    _clock_contact(layout, cell, offset + 10.0, offset + 10.6, 12.4,
                   offset + 10.1, enable_y)
    _clock_contact(layout, cell, offset + 14.0, offset + 16.2, 12.4,
                   offset + 16.2, enable_b_y)
    _sr_clock_contact(layout, cell, offset + 10.0, offset + 9.6, 17.0,
                      offset + 7.8, enable_b_y, offset + 7.2)
    _clock_contact(layout, cell, offset + 14.0, offset + 12.2, 17.0,
                   offset + 13.4, enable_y)

    _sr_gate_route(layout, cell, offset + 22.0, offset + 22.2, 9.6,
                   offset + 22.2, 17.0)
    _sr_gate_route(layout, cell, offset + 28.5, offset + 28.5, 9.6,
                   offset + 28.7, 23.0)


def _sr_control_routes(layout, cell, last_offset):
    """Join both core SB/RB gates and expose each control on MET3."""
    s_last = max(27.5, last_offset + 23.2)
    r_last = max(34.6, last_offset + 29.7)
    rect(layout, cell, "MET2", 21.0, 16.5, s_last, 17.5)
    rect(layout, cell, "MET2", 27.7, 25.4, r_last, 26.4)
    rect(layout, cell, "MET2", 28.2, 23.0, 29.2, 26.1)
    rect(layout, cell, "MET2", 33.1, 23.0, 34.1, 26.1)
    if last_offset > 0:
        rect(layout, cell, "MET2", last_offset + 28.2, 23.0,
             last_offset + 29.2, 26.1)

    _via2(layout, cell, 26.5, 17.0)
    rect(layout, cell, "MET3", 26.5, 16.4, 29.0, 17.6)
    rect(layout, cell, "MET3", 27.0, 11.1, 29.0, 17.6)
    _via2(layout, cell, 33.6, 23.0)
    rect(layout, cell, "MET3", 32.6, 11.1, 34.6, 24.0)


def _sr_cdl_core(stage, data_in, data_out, enable, enable_b, set_b, reset_b):
    x, qb, nq, nqb = ("X" + stage, "QB" + stage, "NQ" + stage, "NQB" + stage)
    devices = [
        ("MN%sIN" % stage, x, enable, data_in, "VSS", "nmos4", 3),
        ("MP%sIN" % stage, x, enable_b, data_in, "VDD", "pmos4", 6),
        ("MN%sFB" % stage, x, enable_b, data_out, "VSS", "nmos4", 3),
        ("MP%sFB" % stage, x, enable, data_out, "VDD", "pmos4", 6),
        ("MN%sQ0" % stage, data_out, qb, nq, "VSS", "nmos4", 6),
        ("MN%sQ1" % stage, nq, set_b, "VSS", "VSS", "nmos4", 6),
        ("MP%sQ0" % stage, data_out, qb, "VDD", "VDD", "pmos4", 6),
        ("MP%sQ1" % stage, data_out, set_b, "VDD", "VDD", "pmos4", 6),
        ("MN%sQB0" % stage, qb, x, nqb, "VSS", "nmos4", 6),
        ("MN%sQB1" % stage, nqb, reset_b, "VSS", "VSS", "nmos4", 6),
        ("MP%sQB0" % stage, qb, x, "VDD", "VDD", "pmos4", 6),
        ("MP%sQB1" % stage, qb, reset_b, "VDD", "VDD", "pmos4", 6),
    ]
    return ["%s %s %s %s %s %s W=%du L=0.5u" % device
            for device in devices]


def build_latchsr(layout):
    width = 41.6
    cell, spec = frame(layout, "LATCHSRX1", width, target_width=width)
    _clock_prefix(layout, cell, spec, 14.2, 10.8, pin_name="EN")
    rect(layout, cell, "MET2", 1.6, 13.7, width - 0.6, 14.7)
    rect(layout, cell, "MET2", 4.8, 10.3, width - 0.6, 11.3)
    _sr_core_geometry(layout, cell, 0.0, 14.2, 10.8)
    _sr_control_routes(layout, cell, 0.0)

    pin(layout, cell, spec, "D", "INPUT", "MET3",
        [(7.0, 10.0, 9.0, 13.7)])
    pin(layout, cell, spec, "Q", "OUTPUT", "MET3",
        [(15.0, 10.0, 17.0, 13.7)])
    pin(layout, cell, spec, "SB", "INPUT", "MET3",
        [(27.0, 11.1, 29.0, 13.7)])
    pin(layout, cell, spec, "RB", "INPUT", "MET3",
        [(32.6, 11.1, 34.6, 13.7)])
    spec.pins = {name: spec.pins[name]
                 for name in ("D", "EN", "Q", "SB", "RB", "VDD", "VSS")}
    spec.cdl = "\n".join(
        [".SUBCKT LATCHSRX1 D EN Q SB RB VDD VSS"] +
        _sr_cdl_core("L", "D", "Q", "EN", "ENB", "SB", "RB") +
        ["MNLEN ENB EN VSS VSS nmos4 W=3u L=0.5u",
         "MPLEN ENB EN VDD VDD pmos4 W=6u L=0.5u",
         ".ENDS LATCHSRX1"]) + "\n"
    spec.verilog = (
        "module LATCHSRX1(input D, input EN, input SB, input RB, output reg Q); "
        "always @* begin if (!SB) Q = 1'b1; else if (!RB) Q = 1'b0; "
        "else if (EN) Q = D; end endmodule\n")
    spec.notes = [
        "Native noninverting 12-MOS static SR core with one shared 2-MOS "
        "enable inverter; active-low set has priority.",
        "Input and feedback transmission gates clamp both stored bits while "
        "EN is low; EN high resumes transparent D tracking.",
    ]
    return spec


def build_dffsr(layout):
    width = 70.4
    second = 30.0
    cell, spec = frame(layout, "DFFSRX1", width, target_width=width)
    _clock_prefix(layout, cell, spec, 10.8, 14.0, pin_name="CLK")
    rect(layout, cell, "MET2", 1.6, 10.3, width - 0.6, 11.3)
    rect(layout, cell, "MET2", 4.8, 13.5, width - 0.6, 14.5)
    _sr_core_geometry(layout, cell, 0.0, 14.0, 10.8)
    _sr_core_geometry(layout, cell, second, 10.8, 14.0)
    _sr_control_routes(layout, cell, second)
    rect(layout, cell, "MET3", 15.4, 7.4, second + 9.0, 8.6)

    pin(layout, cell, spec, "D", "INPUT", "MET3",
        [(7.0, 10.0, 9.0, 13.7)])
    pin(layout, cell, spec, "Q", "OUTPUT", "MET3",
        [(second + 15.0, 10.0, second + 17.0, 13.7)])
    pin(layout, cell, spec, "S", "INPUT", "MET3",
        [(27.0, 11.1, 29.0, 13.7)])
    pin(layout, cell, spec, "R", "INPUT", "MET3",
        [(32.6, 11.1, 34.6, 13.7)])
    spec.pins = {name: spec.pins[name]
                 for name in ("D", "CLK", "S", "R", "Q", "VDD", "VSS")}
    spec.cdl = "\n".join(
        [".SUBCKT DFFSRX1 D CLK S R Q VDD VSS",
         "MNCLK CLKB CLK VSS VSS nmos4 W=3u L=0.5u",
         "MPCLK CLKB CLK VDD VDD pmos4 W=6u L=0.5u"] +
        _sr_cdl_core("M", "D", "M", "CLKB", "CLK", "S", "R") +
        _sr_cdl_core("S", "M", "Q", "CLK", "CLKB", "S", "R") +
        [".ENDS DFFSRX1"]) + "\n"
    spec.verilog = (
        "module DFFSRX1(input D, input CLK, input S, input R, output reg Q); "
        "wire R_EFF; assign R_EFF = R | ~S; "
        "always @(posedge CLK or negedge S or negedge R_EFF) "
        "if (!S) Q <= 1'b1; else if (!R_EFF) Q <= 1'b0; else Q <= D; "
        "endmodule\n")
    spec.notes = [
        "Native two-stage 26-MOS positive-edge DFFSR; both static 12-MOS "
        "noninverting SR cores clamp both stages during asynchronous controls.",
        "One shared 2-MOS CLK inverter clocks master/slave complements; "
        "active-low set priority and release-sensitive RTL are preserved.",
    ]
    return spec


def build_cells(layout, source_root=None):
    return [build_dffpos(layout), build_dffneg(layout), build_latch(layout),
            build_latchnand(layout), build_latchsr(layout), build_dffsr(layout)]
