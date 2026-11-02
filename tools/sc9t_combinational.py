"""Combinational 9T cells.

NAND2 is the first real cell after INVX1. AOI21 uses split C-device islands so
the C parallel/series connections do not share the A/B diffusion; the extra
width buys a clean M1 channel for net17 and Y.
"""
from sc9t_geometry import (frame, rect, polygon, pin, contact, label,
                            CellSpec, Pin, db, LAYERS, HEIGHT, SITE, NWELL_BOTTOM)


def build_nand2(layout):
    cell, spec = frame(layout, "NAND2X1", 9.6, target_width=9.6)

    rect(layout, cell, "ACT", 0.5, 1.9, 9.1, 7.9)
    rect(layout, cell, "ACT", 0.7, 18.1, 8.9, 24.1)
    rect(layout, cell, "NSD", -0.3, 1.4, 9.9, 8.4)
    rect(layout, cell, "PSD", -0.3, 17.6, 9.9, 24.6)

    polygon(layout, cell, "POLY1", [
        (3.25, 1.4), (3.25, 10.0), (0.9, 10.0), (0.9, 11.6),
        (3.25, 11.6), (3.25, 24.6), (3.75, 24.6), (3.75, 1.4)])
    polygon(layout, cell, "POLY1", [
        (5.85, 1.4), (5.85, 24.6), (6.35, 24.6), (6.35, 11.6),
        (8.7, 11.6), (8.7, 10.0), (6.35, 10.0), (6.35, 1.4)])

    contact(layout, cell, 1.7, 10.8, metal=False)
    contact(layout, cell, 7.9, 10.8, metal=False)

    for y in (4.6, 5.8, 7.0):
        contact(layout, cell, 1.9, y, metal=False)
    for y in (2.8, 4.0, 5.2):
        contact(layout, cell, 7.7, y, metal=False)
    for x in (1.9, 7.7):
        for y in (18.9, 20.1, 21.3):
            contact(layout, cell, x, y, metal=False)
    for y in (18.9, 20.1, 21.3):
        contact(layout, cell, 4.8, y, metal=False)

    for name, strap in (("VDD", (1.0, 18, 2.8, 26)),
                        ("VDD", (6.8, 18, 8.6, 26)),
                        ("VSS", (6.8, 1, 8.6, 6.1))):
        rect(layout, cell, "MET1", *strap)
        spec.pins[name].rects.append(strap)

    pin(layout, cell, spec, "A", "INPUT", "MET1", [(0.6, 9.9, 2.6, 13.7)])
    pin(layout, cell, spec, "B", "INPUT", "MET1", [(7.0, 9.9, 9.0, 13.7)])
    pin(layout, cell, spec, "Y", "OUTPUT", "MET1", [
        (1.0, 3.7, 3.9, 7.9),
        (3.8, 6.9, 4.8, 22.2),
        (3.8, 10.0, 5.8, 13.7),
        (3.8, 18.0, 5.8, 22.2),
    ], label_all=False)

    spec.cdl = (".SUBCKT NAND2X1 A B Y VDD VSS\n"
                "MN0 net08 B VSS VSS nmos4 W=6u L=0.5u\n"
                "MN1 Y A net08 VSS nmos4 W=6u L=0.5u\n"
                "MP0 Y B VDD VDD pmos4 W=6u L=0.5u\n"
                "MP1 Y A VDD VDD pmos4 W=6u L=0.5u\n.ENDS NAND2X1\n")
    spec.verilog = ("module NAND2X1(input A, input B, output Y); "
                    "assign Y = ~(A & B); endmodule\n")
    spec.notes = [
        "NMOS series middle node is diffusion-only; no CONT and no M1.",
        "Y crosses the inter-gate channel and contacts the PMOS middle (Y).",
        "VDD/VSS/Y straps are LEF pins; no 0/0 boundary.",
    ]
    return spec


def build_aoi21(layout):
    """AOI21X1 at 16.0 x 27.

    Split C devices keep the C parallel/series connections out of the A/B
    diffusion. The extra 2 sites buy a clean M1 channel for net17 and Y; a
    12.8 um version is a later optimization.
    """
    cell, spec = frame(layout, "AOI21X1", 16.0, target_width=16.0)

    rect(layout, cell, "ACT", 0.7, 1.9, 8.55, 7.9)
    rect(layout, cell, "ACT", 9.55, 1.9, 15.3, 4.9)
    rect(layout, cell, "ACT", 0.7, 15.1, 8.55, 24.1)
    rect(layout, cell, "ACT", 9.55, 15.1, 15.3, 24.1)
    rect(layout, cell, "NSD", -0.3, 1.4, 16.3, 8.4)
    rect(layout, cell, "PSD", -0.3, 14.6, 16.3, 24.6)

    polygon(layout, cell, "POLY1", [
        (2.55, 1.4), (2.55, 10.0), (0.9, 10.0), (0.9, 11.6),
        (2.55, 11.6), (2.55, 24.6), (3.05, 24.6), (3.05, 1.4)])
    polygon(layout, cell, "POLY1", [
        (5.75, 1.4), (5.75, 10.0), (4.1, 10.0), (4.1, 11.6),
        (5.75, 11.6), (5.75, 24.6), (6.25, 24.6), (6.25, 1.4)])
    polygon(layout, cell, "POLY1", [
        (12.0, 1.4), (12.0, 10.0), (7.4, 10.0), (7.4, 11.6),
        (12.0, 11.6), (12.0, 24.6), (12.5, 24.6), (12.5, 1.4)])

    for x in (1.7, 4.9, 8.2):
        contact(layout, cell, x, 10.8, metal=False)

    # NMOS: A/B series (left VSS -> net18 -> Y), C parallel (Y -> VSS).
    for y in (2.8, 4.0, 5.2):
        contact(layout, cell, 1.5, y, metal=False)
        contact(layout, cell, 7.5, y, metal=False)
    for y in (2.8, 4.0):
        contact(layout, cell, 10.5, y, metal=False)
        contact(layout, cell, 14.0, y, metal=False)

    # PMOS: A/B parallel (VDD -> net17 -> VDD), C series (net17 -> Y).
    for y in (17.0, 18.2, 19.4):
        for x in (1.5, 4.7, 7.4, 10.5, 14.0):
            contact(layout, cell, x, y, metal=False)

    for name, strap in (("VDD", (0.6, 15, 2.4, 26)),
                        ("VDD", (6.5, 15.9, 8.3, 26)),
                        ("VSS", (0.6, 1, 2.4, 6.1)),
                        ("VSS", (13.1, 1, 14.9, 4.9))):
        rect(layout, cell, "MET1", *strap)
        spec.pins[name].rects.append(strap)

    # Left gate is B and right gate is A. Reading from VSS this is
    # VSS-B-net18-A-Y, i.e. the CDL Y-A-net18-B-VSS series order. The vendor
    # 12T cell relies on gate recognition for the opposite ordering; keeping
    # the physical order identical to the CDL avoids that dependency.
    pin(layout, cell, spec, "B", "INPUT", "MET1", [(0.6, 9.9, 2.6, 12.9)])
    pin(layout, cell, spec, "A", "INPUT", "MET1", [(3.8, 9.9, 5.8, 12.9)])
    pin(layout, cell, spec, "C", "INPUT", "MET1", [(7.0, 9.9, 9.1, 12.9)])
    pin(layout, cell, spec, "Y", "OUTPUT", "MET1", [(13.0, 10.0, 14.8, 12.9)])

    # net17: PMOS A/B middle -> C PMOS source. Runs below the PMOS active.
    rect(layout, cell, "MET1", 3.8, 13.9, 11.4, 14.9)
    rect(layout, cell, "MET1", 3.8, 13.9, 5.6, 20.4)
    rect(layout, cell, "MET1", 9.6, 13.9, 11.4, 20.4)

    # Y: NMOS A/B drain and NMOS C source are separate islands; join them
    # below the C pin. PMOS C drain joins on the right.
    rect(layout, cell, "MET1", 6.6, 1.9, 8.4, 8.9)
    rect(layout, cell, "MET1", 9.6, 1.9, 11.4, 8.9)
    rect(layout, cell, "MET1", 6.6, 7.9, 11.4, 8.9)
    rect(layout, cell, "MET1", 10.4, 8.9, 11.4, 10.9)
    rect(layout, cell, "MET1", 10.4, 9.9, 15.6, 10.9)
    rect(layout, cell, "MET1", 13.1, 10.9, 14.9, 20.4)

    spec.cdl = (".SUBCKT AOI21X1 A B C Y VDD VSS\n"
                "MN0 Y C VSS VSS nmos4 W=3u L=0.5u\n"
                "MN1 Y A net18 VSS nmos4 W=6u L=0.5u\n"
                "MN2 net18 B VSS VSS nmos4 W=6u L=0.5u\n"
                "MP0 Y C net17 VDD pmos4 W=9u L=0.5u\n"
                "MP1 net17 B VDD VDD pmos4 W=9u L=0.5u\n"
                "MP2 net17 A VDD VDD pmos4 W=9u L=0.5u\n.ENDS AOI21X1\n")
    spec.verilog = ("module AOI21X1(input A, input B, input C, output Y); "
                    "assign Y = ~((A & B) | C); endmodule\n")
    spec.notes = [
        "C devices are separate 3 um NMOS / 9 um PMOS islands.",
        "net17 and Y use the lower M1 channel; no M1 on net18.",
        "16 um width is a routing-relaxed first pass; 12.8 um is a later optimization.",
    ]
    return spec


def build_oai21(layout):
    """OAI21X1 at 16.0 x 27.

    Dual of AOI21: NMOS A/B parallel plus series C, PMOS A/B series plus
    parallel C. Split C islands keep the internal net011 route out of the A/B
    diffusion; net010 stays diffusion-only.
    """
    cell, spec = frame(layout, "OAI21X1", 16.0, target_width=16.0)

    rect(layout, cell, "ACT", 0.7, 1.9, 8.55, 7.9)
    rect(layout, cell, "ACT", 9.55, 1.9, 15.3, 7.9)
    rect(layout, cell, "ACT", 0.7, 15.1, 8.55, 24.1)
    rect(layout, cell, "ACT", 9.55, 18.1, 15.3, 24.1)
    rect(layout, cell, "NSD", -0.3, 1.4, 16.3, 8.4)
    rect(layout, cell, "PSD", -0.3, 14.6, 16.3, 24.6)

    polygon(layout, cell, "POLY1", [
        (2.55, 1.4), (2.55, 10.0), (0.9, 10.0), (0.9, 11.6),
        (2.55, 11.6), (2.55, 24.6), (3.05, 24.6), (3.05, 1.4)])
    polygon(layout, cell, "POLY1", [
        (5.75, 1.4), (5.75, 10.0), (4.1, 10.0), (4.1, 11.6),
        (5.75, 11.6), (5.75, 24.6), (6.25, 24.6), (6.25, 1.4)])
    polygon(layout, cell, "POLY1", [
        (12.0, 1.4), (12.0, 10.0), (7.4, 10.0), (7.4, 11.6),
        (12.0, 11.6), (12.0, 24.6), (12.5, 24.6), (12.5, 1.4)])

    for x in (1.7, 4.9, 8.2):
        contact(layout, cell, x, 10.8, metal=False)

    # NMOS: A/B parallel (VSS -> net011), C series (net011 -> Y).
    for y in (2.8, 4.0, 5.2):
        for x in (1.5, 4.7, 7.4, 10.5, 14.0):
            contact(layout, cell, x, y, metal=False)

    # PMOS: A/B series (VDD -> net010 -> Y), C parallel (VDD -> Y).
    for y in (19.0, 20.2, 21.4):
        contact(layout, cell, 1.5, y, metal=False)
        contact(layout, cell, 7.4, y, metal=False)
        contact(layout, cell, 10.5, y, metal=False)
        contact(layout, cell, 14.0, y, metal=False)

    for name, strap in (("VDD", (0.6, 15, 2.4, 26)),
                        ("VDD", (9.6, 18, 11.4, 26)),
                        ("VSS", (0.6, 1, 2.4, 6.1)),
                        ("VSS", (6.5, 1, 8.3, 6.1))):
        rect(layout, cell, "MET1", *strap)
        spec.pins[name].rects.append(strap)

    # Left gate is B and right gate is A: PMOS VDD-B-net010-A-Y matches the
    # CDL series order; the NMOS A/B parallel pair is order-insensitive.
    pin(layout, cell, spec, "B", "INPUT", "MET1", [(0.6, 9.9, 2.6, 12.9)])
    pin(layout, cell, spec, "A", "INPUT", "MET1", [(3.8, 9.9, 5.8, 12.9)])
    pin(layout, cell, spec, "C", "INPUT", "MET1", [(7.0, 9.9, 9.1, 12.9)])
    pin(layout, cell, spec, "Y", "OUTPUT", "MET1", [(13.0, 10.0, 14.8, 12.9)])

    # net011: NMOS A/B middle -> NMOS C source, below the pins.
    rect(layout, cell, "MET1", 3.8, 7.9, 11.4, 8.9)
    rect(layout, cell, "MET1", 3.8, 1.9, 5.6, 8.9)
    rect(layout, cell, "MET1", 9.6, 1.9, 11.4, 8.9)

    # Y: PMOS A/B right -> PMOS C right -> Y pin.
    rect(layout, cell, "MET1", 6.5, 13.9, 8.3, 22.3)
    rect(layout, cell, "MET1", 13.1, 13.9, 14.9, 22.3)
    rect(layout, cell, "MET1", 6.5, 13.9, 14.9, 14.9)
    rect(layout, cell, "MET1", 13.1, 1.9, 14.9, 22.3)

    spec.cdl = (".SUBCKT OAI21X1 A B C Y VDD VSS\n"
                "MN0 net011 B VSS VSS nmos4 W=6u L=0.5u\n"
                "MN1 net011 A VSS VSS nmos4 W=6u L=0.5u\n"
                "MN2 Y C net011 VSS nmos4 W=6u L=0.5u\n"
                "MP0 Y C VDD VDD pmos4 W=6u L=0.5u\n"
                "MP1 net010 B VDD VDD pmos4 W=9u L=0.5u\n"
                "MP2 Y A net010 VDD pmos4 W=9u L=0.5u\n.ENDS OAI21X1\n")
    spec.verilog = ("module OAI21X1(input A, input B, input C, output Y); "
                    "assign Y = ~((A | B) & C); endmodule\n")
    spec.notes = [
        "NMOS C is 6 um series; PMOS C is 6 um parallel.",
        "net011 uses M1 below the pins; net010 is diffusion-only.",
        "16 um width is a routing-relaxed first pass.",
    ]
    return spec


def build_fill(layout, name, width):
    cell, spec = frame(layout, name, width, target_width=width)
    spec.physical_only = True
    spec.cdl = ".SUBCKT %s VDD VSS\n.ENDS %s\n" % (name, name)
    spec.verilog = "module %s (); endmodule\n" % name
    spec.notes = ["Physical-only fill; no devices; electrical checks skipped."]
    return spec


def build_nor2(layout):
    """NOR2X1 at 9.6 x 27.

    Dual of NAND2: PMOS W=9 series (VDD-A-net05-B-Y), NMOS W=3 parallel.
    The PMOS series middle is diffusion-only; Y runs from the NMOS middle and
    PMOS right drain to the Y pin.
    """
    cell, spec = frame(layout, "NOR2X1", 9.6, target_width=9.6)

    rect(layout, cell, "ACT", 0.7, 1.9, 8.9, 4.9)
    rect(layout, cell, "ACT", 0.7, 15.1, 8.9, 24.1)
    rect(layout, cell, "NSD", -0.3, 1.4, 9.9, 5.4)
    rect(layout, cell, "PSD", -0.3, 14.6, 9.9, 24.6)

    polygon(layout, cell, "POLY1", [
        (3.25, 1.4), (3.25, 10.0), (0.9, 10.0), (0.9, 11.6),
        (3.25, 11.6), (3.25, 24.6), (3.75, 24.6), (3.75, 1.4)])
    polygon(layout, cell, "POLY1", [
        (5.85, 1.4), (5.85, 24.6), (6.35, 24.6), (6.35, 11.6),
        (8.7, 11.6), (8.7, 10.0), (6.35, 10.0), (6.35, 1.4)])

    contact(layout, cell, 1.7, 10.8, metal=False)
    contact(layout, cell, 7.9, 10.8, metal=False)

    # NMOS parallel: left/right VSS, middle Y.
    for y in (2.8, 4.0):
        for x in (1.9, 4.8, 7.7):
            contact(layout, cell, x, y, metal=False)

    # PMOS series: left VDD, middle net05 (diffusion-only), right Y.
    for y in (17.0, 18.2, 19.4):
        contact(layout, cell, 1.9, y, metal=False)
        contact(layout, cell, 7.7, y, metal=False)

    for name, strap in (("VDD", (1.0, 15, 2.8, 26)),
                        ("VSS", (1.0, 1, 2.8, 4.9)),
                        ("VSS", (6.8, 1, 8.6, 4.9))):
        rect(layout, cell, "MET1", *strap)
        spec.pins[name].rects.append(strap)

    pin(layout, cell, spec, "A", "INPUT", "MET1", [(0.6, 9.9, 2.6, 12.9)])
    pin(layout, cell, spec, "Y", "OUTPUT", "MET1", [(3.8, 10.0, 5.8, 12.9)])
    pin(layout, cell, spec, "B", "INPUT", "MET1", [(7.0, 9.9, 9.0, 12.9)])

    # Y: NMOS middle -> PMOS right drain -> middle Y pin. The horizontal sits
    # above the pins (1.0 um spacing) and below the PMOS active.
    rect(layout, cell, "MET1", 3.9, 1.9, 5.7, 14.9)
    rect(layout, cell, "MET1", 3.9, 13.9, 8.6, 14.9)
    rect(layout, cell, "MET1", 6.8, 13.9, 8.6, 20.4)

    spec.cdl = (".SUBCKT NOR2X1 A B Y VDD VSS\n"
                "MN0 Y B VSS VSS nmos4 W=3u L=0.5u\n"
                "MN1 Y A VSS VSS nmos4 W=3u L=0.5u\n"
                "MP0 net05 A VDD VDD pmos4 W=9u L=0.5u\n"
                "MP1 Y B net05 VDD pmos4 W=9u L=0.5u\n.ENDS NOR2X1\n")
    spec.verilog = ("module NOR2X1(input A, input B, output Y); "
                    "assign Y = ~(A | B); endmodule\n")
    spec.notes = [
        "PMOS series middle net05 is diffusion-only.",
        "NMOS parallel middle is Y; Y routes below the pins.",
    ]
    return spec


def build_nand3(layout):
    """NAND3X1 at 16.0 x 27.

    NMOS W=6 series (VSS-C-net011-B-net08-A-Y); PMOS W=6 parallel. The series
    middle nodes are diffusion-only. Pins are C/B/A left-to-right to match the
    CDL series order; Y is on the right.
    """
    cell, spec = frame(layout, "NAND3X1", 16.0, target_width=16.0)

    rect(layout, cell, "ACT", 0.7, 1.9, 15.3, 7.9)
    rect(layout, cell, "ACT", 0.7, 18.1, 15.3, 24.1)
    rect(layout, cell, "NSD", -0.3, 1.4, 16.3, 8.4)
    rect(layout, cell, "PSD", -0.3, 17.6, 16.3, 24.6)

    polygon(layout, cell, "POLY1", [
        (2.55, 1.4), (2.55, 10.0), (0.9, 10.0), (0.9, 11.6),
        (2.55, 11.6), (2.55, 24.6), (3.05, 24.6), (3.05, 1.4)])
    polygon(layout, cell, "POLY1", [
        (5.75, 1.4), (5.75, 10.0), (4.1, 10.0), (4.1, 11.6),
        (5.75, 11.6), (5.75, 24.6), (6.25, 24.6), (6.25, 1.4)])
    polygon(layout, cell, "POLY1", [
        (8.95, 1.4), (8.95, 10.0), (7.3, 10.0), (7.3, 11.6),
        (8.95, 11.6), (8.95, 24.6), (9.45, 24.6), (9.45, 1.4)])

    for x in (1.7, 4.9, 8.1):
        contact(layout, cell, x, 10.8, metal=False)

    for y in (2.8, 4.0, 5.2):
        contact(layout, cell, 1.5, y, metal=False)
        contact(layout, cell, 12.0, y, metal=False)

    for y in (19.0, 20.2, 21.4):
        for x in (1.5, 4.5, 7.5, 12.0):
            contact(layout, cell, x, y, metal=False)

    for name, strap in (("VDD", (0.6, 18, 2.4, 26)),
                        ("VDD", (6.5, 18, 8.5, 26)),
                        ("VSS", (0.6, 1, 2.4, 6.1))):
        rect(layout, cell, "MET1", *strap)
        spec.pins[name].rects.append(strap)

    pin(layout, cell, spec, "C", "INPUT", "MET1", [(0.6, 9.9, 2.6, 12.9)])
    pin(layout, cell, spec, "B", "INPUT", "MET1", [(3.8, 9.9, 5.8, 12.9)])
    pin(layout, cell, spec, "A", "INPUT", "MET1", [(7.0, 9.9, 9.0, 12.9)])
    pin(layout, cell, spec, "Y", "OUTPUT", "MET1", [(10.4, 10.0, 12.2, 12.9)])

    rect(layout, cell, "MET1", 3.6, 13.9, 5.4, 22.3)
    rect(layout, cell, "MET1", 11.1, 1.9, 12.9, 22.3)
    rect(layout, cell, "MET1", 3.6, 13.9, 12.9, 14.9)

    spec.cdl = (".SUBCKT NAND3X1 A B C Y VDD VSS\n"
                "MN0 net011 C VSS VSS nmos4 W=6u L=0.5u\n"
                "MN1 net08 B net011 VSS nmos4 W=6u L=0.5u\n"
                "MN2 Y A net08 VSS nmos4 W=6u L=0.5u\n"
                "MP0 Y B VDD VDD pmos4 W=6u L=0.5u\n"
                "MP1 Y C VDD VDD pmos4 W=6u L=0.5u\n"
                "MP2 Y A VDD VDD pmos4 W=6u L=0.5u\n.ENDS NAND3X1\n")
    spec.verilog = ("module NAND3X1(input A, input B, input C, output Y); "
                    "assign Y = ~(A & B & C); endmodule\n")
    spec.notes = ["Series middle nodes net011/net08 are diffusion-only.",
                  "Pins are C/B/A left-to-right to match the CDL series order."]
    return spec


def _label_free_core(layout, source, target):
    """Copy a cell's geometry but not its text, for hierarchical composites."""
    existing = layout.cell(target)
    if existing is not None:
        return existing
    src = layout.cell(source)
    dst = layout.create_cell(target)
    for li in layout.layer_indexes():
        info = layout.get_info(li)
        if info.layer in (42, 235):
            continue
        for shape in src.shapes(li).each():
            if shape.is_box():
                dst.shapes(li).insert(shape.box)
            elif shape.is_polygon():
                dst.shapes(li).insert(shape.polygon)
    return dst


def build_bufx2(layout):
    """BUFX2 built from two label-free INVX1 cores (hierarchical prototype)."""
    cell = layout.create_cell("BUFX2")
    inv = _label_free_core(layout, "INVX1", "_INVX1_CORE")
    cell.insert(db.CellInstArray(inv.cell_index(), db.Trans(0, 0)))
    cell.insert(db.CellInstArray(inv.cell_index(), db.Trans(6400, 0)))
    rect(layout, cell, "BOUNDARY", 0, 0, 12.8, 27)

    # Stage 1 Y -> stage 2 A, routed above the pin band.
    rect(layout, cell, "MET1", 5.8, 14.7, 7.0, 15.7)
    rect(layout, cell, "MET1", 6.9, 13.2, 7.9, 15.7)

    spec = CellSpec("BUFX2", 12.8)
    spec.pins["A"] = Pin("INPUT", "MET1", [(0.6, 9.9, 2.6, 13.7)])
    spec.pins["Y"] = Pin("OUTPUT", "MET1", [(10.4, 10.0, 12.2, 13.7)])
    spec.pins["VDD"] = Pin("INOUT", "MET1", [(-0.9, 26, 13.7, 28)])
    spec.pins["VSS"] = Pin("INOUT", "MET1", [(-0.9, -1, 13.7, 1)])
    for name, x, y in (("A", 1.6, 11.8), ("Y", 11.3, 11.85),
                       ("VDD", 6.4, 27.0), ("VSS", 6.4, 0.0)):
        label(layout, cell, "MET1", name, x, y)
    spec.cdl = (".SUBCKT BUFX2 A Y VDD VSS\n"
                "X1 A n1 VDD VSS INVX1\n"
                "X2 n1 Y VDD VSS INVX1\n.ENDS BUFX2\n")
    spec.verilog = "module BUFX2(input A, output Y); assign Y = A; endmodule\n"
    spec.notes = ["Hierarchical two-INVX1 prototype; top pins at child pin shapes."]
    return spec


_LEAF_PORTS = {
    "INVX1": ["A", "Y", "VDD", "VSS"],
    "NAND2X1": ["A", "B", "Y", "VDD", "VSS"],
    "NOR2X1": ["A", "B", "Y", "VDD", "VSS"],
    "NAND3X1": ["A", "B", "C", "Y", "VDD", "VSS"],
    "INVX2": ["A", "Y", "VDD", "VSS"],
    "AOI21X1": ["A", "B", "C", "Y", "VDD", "VSS"],
    "OAI21X1": ["A", "B", "C", "Y", "VDD", "VSS"],
    "AOI22X1": ["A", "B", "C", "D", "Y", "VDD", "VSS"],
    "TBUFX1": ["A", "EN", "Y", "VDD", "VSS"],
    "TGX1": ["A", "EN", "ENB", "Y", "VDD", "VSS"],
}
_LEAF_DEVICES = {
    "INVX1": [("nmos4", "Y", "A", "VSS", "VSS", 3),
              ("pmos4", "Y", "A", "VDD", "VDD", 6)],
    "NAND2X1": [("nmos4", "net08", "B", "VSS", "VSS", 6),
                ("nmos4", "Y", "A", "net08", "VSS", 6),
                ("pmos4", "Y", "B", "VDD", "VDD", 6),
                ("pmos4", "Y", "A", "VDD", "VDD", 6)],
    "NOR2X1": [("nmos4", "Y", "B", "VSS", "VSS", 3),
               ("nmos4", "Y", "A", "VSS", "VSS", 3),
               ("pmos4", "net05", "A", "VDD", "VDD", 9),
               ("pmos4", "Y", "B", "net05", "VDD", 9)],
    "INVX2": [("nmos4", "Y", "A", "VSS", "VSS", 3),
              ("nmos4", "Y", "A", "VSS", "VSS", 3),
              ("pmos4", "Y", "A", "VDD", "VDD", 6),
              ("pmos4", "Y", "A", "VDD", "VDD", 6)],
    "TGX1": [("nmos4", "Y", "EN", "A", "VSS", 3),
             ("pmos4", "Y", "ENB", "A", "VDD", 6)],
    "TBUFX1": [("nmos4", "Y", "EN", "A", "VSS", 3),
               ("pmos4", "Y", "ENB", "A", "VDD", 6),
               ("nmos4", "ENB", "EN", "VSS", "VSS", 3),
               ("pmos4", "ENB", "EN", "VDD", "VDD", 6)],
    "AOI21X1": [("nmos4", "Y", "C", "VSS", "VSS", 3),
                ("nmos4", "Y", "A", "net18", "VSS", 6),
                ("nmos4", "net18", "B", "VSS", "VSS", 6),
                ("pmos4", "Y", "C", "net17", "VDD", 9),
                ("pmos4", "net17", "B", "VDD", "VDD", 9),
                ("pmos4", "net17", "A", "VDD", "VDD", 9)],
    "OAI21X1": [("nmos4", "net011", "B", "VSS", "VSS", 6),
                ("nmos4", "net011", "A", "VSS", "VSS", 6),
                ("nmos4", "Y", "C", "net011", "VSS", 6),
                ("pmos4", "Y", "C", "VDD", "VDD", 6),
                ("pmos4", "net010", "B", "VDD", "VDD", 9),
                ("pmos4", "Y", "A", "net010", "VDD", 9)],
    "AOI22X1": [("nmos4", "n1", "A", "VSS", "VSS", 6),
                ("nmos4", "Y", "B", "n1", "VSS", 6),
                ("nmos4", "n2", "C", "VSS", "VSS", 6),
                ("nmos4", "Y", "D", "n2", "VSS", 6),
                ("pmos4", "n3", "A", "VDD", "VDD", 6),
                ("pmos4", "VDD", "B", "n3", "VDD", 6),
                ("pmos4", "n3", "C", "Y", "VDD", 6),
                ("pmos4", "n3", "D", "Y", "VDD", 6)],
    "NAND3X1": [("nmos4", "net011", "C", "VSS", "VSS", 6),
                ("nmos4", "net08", "B", "net011", "VSS", 6),
                ("nmos4", "Y", "A", "net08", "VSS", 6),
                ("pmos4", "Y", "B", "VDD", "VDD", 6),
                ("pmos4", "Y", "C", "VDD", "VDD", 6),
                ("pmos4", "Y", "A", "VDD", "VDD", 6)],
}


def _copy_flat(layout, dst, src, trans):
    for li in layout.layer_indexes():
        info = layout.get_info(li)
        if info.layer in (42, 235):
            continue
        for shape in src.shapes(li).each():
            if shape.is_box():
                dst.shapes(li).insert(shape.box.transformed(trans))
            elif shape.is_polygon():
                dst.shapes(li).insert(shape.polygon.transformed(trans))
    for inst in src.each_inst():
        _copy_flat(layout, dst, inst.cell, trans * inst.trans)


_LEAF_PORTS["INVX4"] = ["A", "Y", "VDD", "VSS"]
_LEAF_PORTS["INVX8"] = ["A", "Y", "VDD", "VSS"]
_LEAF_DEVICES["INVX4"] = ([("nmos4", "Y", "A", "VSS", "VSS", 3)] * 4
                          + [("pmos4", "Y", "A", "VDD", "VDD", 6)] * 4)
_LEAF_DEVICES["INVX8"] = ([("nmos4", "Y", "A", "VSS", "VSS", 3)] * 8
                          + [("pmos4", "Y", "A", "VDD", "VDD", 6)] * 8)

_LEAF_PORTS["TBUFX2"] = ["A", "EN", "Y", "VDD", "VSS"]
_LEAF_DEVICES["TBUFX2"] = [
    ("nmos4", "Y", "EN", "A", "VSS", 3),
    ("pmos4", "Y", "ENB", "A", "VDD", 6),
    ("nmos4", "A", "EN", "Y", "VSS", 3),
    ("pmos4", "A", "ENB", "Y", "VDD", 6),
    ("nmos4", "ENB", "EN", "VSS", "VSS", 3),
    ("pmos4", "ENB", "EN", "VDD", "VDD", 6),
]
_LEAF_PORTS["MUX2X1"] = ["S", "A", "B", "Y", "VDD", "VSS"]
_LEAF_DEVICES["MUX2X1"] = [
    ("nmos4", "Y", "S", "A", "VSS", 3),
    ("pmos4", "Y", "SB", "A", "VDD", 6),
    ("nmos4", "Y", "SB", "B", "VSS", 3),
    ("pmos4", "Y", "S", "B", "VDD", 6),
    ("nmos4", "SB", "S", "VSS", "VSS", 3),
    ("pmos4", "SB", "S", "VDD", "VDD", 6),
]

_NETLISTS = {}


def _flatten_cdl(instances, netmap, prefix, lines, own_scope=""):
    for index, (cell, port_map) in enumerate(instances):
        scope = "%s%d" % (prefix, index + 1)
        submap = {}
        ports = _LEAF_PORTS[cell] if cell in _LEAF_PORTS else _NETLISTS[cell][0]
        for port in ports:
            raw = port_map[port]
            # A parent port maps through netmap; anything else is internal to the
            # instance being expanded and must carry that instance's scope.
            submap[port] = netmap[raw] if raw in netmap else own_scope + raw
        if cell in _NETLISTS:
            _flatten_cdl(_NETLISTS[cell][1], submap, scope + "_", lines, scope + "_")
            continue
        for device_index, (model, d, g, s, b, width) in enumerate(_LEAF_DEVICES[cell]):
            def net(raw, m=submap, scope=scope):
                return m[raw] if raw in m else scope + "_" + raw
            lines.append("M%s_%d %s %s %s %s %s W=%du L=0.5u" %
                         (scope, device_index, net(d), net(g), net(s), net(b), model, width))


def _expand_cdl(name, ports, instances):
    lines = [".SUBCKT %s %s" % (name, " ".join(ports))]
    _flatten_cdl(instances, {}, "x", lines)
    lines.append(".ENDS %s" % name)
    return chr(10).join(lines) + chr(10)


def _flat_composite(layout, name, width, placements, routes, pins, ports, instances,
                    verilog, notes, m2_routes=(), vias=(), bare_vias=(), extra=None,
                    height=27):
    cell = layout.create_cell(name)
    for index, (core, x, y) in enumerate(placements):
        core_cell = _label_free_core(layout, core, "_%s_CORE_%s_%d" % (core, name, index))
        cell.insert(db.CellInstArray(core_cell.cell_index(), db.Trans(round(x * 1000), round(y * 1000))))
    cell.flatten(-1)
    rect(layout, cell, "BOUNDARY", 0, 0, width, height)
    # Match the shared frame/filler well floor; narrow fill gaps must not leave
    # well notches. An 18T cell spans the union of two mirrored 9T wells.
    if height > 27:
        rect(layout, cell, "NWELL", -1.3, NWELL_BOTTOM, width + 1.3, 2 * HEIGHT - NWELL_BOTTOM)
    else:
        rect(layout, cell, "NWELL", -1.3, NWELL_BOTTOM, width + 1.3, height + 1.4)
    for route in routes:
        rect(layout, cell, "MET1", *route)
    for route in m2_routes:
        rect(layout, cell, "MET2", *route)
    for x, y in vias:
        rect(layout, cell, "MET1", x - 1.0, y - 1.0, x + 1.0, y + 1.0)
        rect(layout, cell, "VIA1", x - 0.4, y - 0.4, x + 0.4, y + 0.4)
        rect(layout, cell, "MET2", x - 1.0, y - 1.0, x + 1.0, y + 1.0)
    for x, y in bare_vias:
        # The caller already drew the M1 pad; only VIA1 and the M2 pad are new.
        rect(layout, cell, "VIA1", x - 0.4, y - 0.4, x + 0.4, y + 0.4)
        rect(layout, cell, "MET2", x - 1.0, y - 1.0, x + 1.0, y + 1.0)
    if extra is not None:
        extra(layout, cell)
    if height == HEIGHT:
        # Off-site device packing must not move guard taps off the row lattice.
        # All rail contacts use phase 1.3 um (MY gives phase 1.9), so arbitrary
        # site-staggered rows can only merge into legal 0.6 or 1.2 um contacts.
        cuts = cell.shapes(layout.layer(LAYERS["CONT"], 0))
        for shape in list(cuts.each()):
            if shape.is_box() and shape.box.center().y in (0, round(HEIGHT * 1000)):
                cuts.erase(shape)
        active = db.Region(cell.begin_shapes_rec(layout.layer(LAYERS["ACT"], 0))).merged()
        rail_metal = db.Region(cell.begin_shapes_rec(layout.layer(LAYERS["MET1"], 0))).merged()
        for y in (0, HEIGHT):
            for site in range(round(width / SITE)):
                x = 1.3 + site * SITE
                enclosure = db.Region(db.Box(round((x - .9) * 1000), round((y - .9) * 1000),
                                            round((x + .9) * 1000), round((y + .9) * 1000)))
                if not (enclosure - active).is_empty() or not (enclosure - rail_metal).is_empty():
                    raise ValueError("%s guard tap lacks active/metal enclosure" % name)
                contact(layout, cell, x, y, metal=False)
    spec = CellSpec(name, width)
    # The declared pin rectangles are a contract; the child cores draw pads of
    # their own size (NOR2 stops at y 12.9, NAND2 at 13.7).  Publish the metal
    # that actually exists so the LEF never promises geometry the GDS lacks.
    metal = db.Region(cell.begin_shapes_rec(layout.layer(LAYERS["MET1"], 0)))
    for pname, direction, rects in pins:
        x1, y1, x2, y2 = rects[0]
        inside = metal & db.Region(db.Box(int(x1 * 1000), int(y1 * 1000),
                                          int(x2 * 1000), int(y2 * 1000)))
        # Take the single piece that carries the pin, not the bbox of all of
        # them: two pads on the same net would otherwise publish an empty gap.
        centre = db.Region(db.Box(int(((x1 + x2) / 2 - 0.05) * 1000),
                                  int(((y1 + y2) / 2 - 0.05) * 1000),
                                  int(((x1 + x2) / 2 + 0.05) * 1000),
                                  int(((y1 + y2) / 2 + 0.05) * 1000)))
        piece = None
        for polygon_shape in inside.each():
            if not (db.Region(polygon_shape) & centre).is_empty():
                piece = polygon_shape
                break
        box = piece.bbox() if piece is not None else inside.bbox()
        published = [(box.left / 1000.0, box.bottom / 1000.0,
                      box.right / 1000.0, box.top / 1000.0)] if not inside.is_empty() else rects
        spec.pins[pname] = Pin(direction, "MET1", published)
        label(layout, cell, "MET1", pname, (published[0][0] + published[0][2]) / 2,
              (published[0][1] + published[0][3]) / 2)
    if height > 27:
        # An 18T cell carries a full-width VDD rail on the middle line and a
        # full-width VSS rail at the bottom. Both are drawn here because the
        # child cores only carry their own partial straps. There is deliberately
        # no VSS rail at y = height: it would be an unconnected second net, and
        # tying it down with a MET2 column shorted EN to VSS in the prototype
        # (see doc/18T_PLAN.md).
        rect(layout, cell, "MET1", -0.9, 26, width + 0.9, 28)
        rect(layout, cell, "MET1", -0.9, -1, width + 0.9, 1)
    spec.pins["VDD"] = Pin("INOUT", "MET1", [(-0.9, 26, width + 0.9, 28)])
    spec.pins["VSS"] = Pin("INOUT", "MET1", [(-0.9, -1, width + 0.9, 1)])
    label(layout, cell, "MET1", "VDD", width / 2, 27.0)
    label(layout, cell, "MET1", "VSS", width / 2, 0.0)
    _NETLISTS[name] = (ports, instances)
    spec.cdl = _expand_cdl(name, ports, instances)
    spec.verilog = verilog
    spec.notes = notes
    return spec


def _flat_inv_chain(layout, name, stages):
    width = 6.4 * stages
    placements = [("INVX1", 6.4 * i, 0) for i in range(stages)]
    routes = []
    for i in range(stages - 1):
        x = 6.4 * i
        routes += [(x + 3.8, 7.9, x + 9.0, 8.9),
                   (x + 3.8, 7.9, x + 5.8, 10.1),
                   (x + 7.0, 7.9, x + 9.0, 10.1)]
    pins = [("A", "INPUT", [(0.6, 9.9, 2.6, 13.7)]),
            ("Y", "OUTPUT", [(6.4 * (stages - 1) + 4.0, 10.0,
                              6.4 * (stages - 1) + 5.8, 13.7)])]
    instances = []
    for i in range(stages):
        instances.append(("INVX1", {"A": "A" if i == 0 else "n%d" % i,
                                    "Y": "Y" if i == stages - 1 else "n%d" % (i + 1),
                                    "VDD": "VDD", "VSS": "VSS"}))
    return _flat_composite(layout, name, width, placements, routes, pins,
                           ["A", "Y", "VDD", "VSS"], instances,
                           "module %s(input A, output Y); assign Y = A; endmodule\n" % name,
                           ["Flat %d-stage INVX1 buffer." % stages])


def build_clkbuf1(layout):
    return _flat_inv_chain(layout, "CLKBUFX1", 2)


def _flat_gate_inv(layout, name, gate, gate_ports, function):
    width = 16.0
    placements = [(gate, 0, 0), ("INVX1", 9.6, 0)]
    routes = [(3.8, 7.9, 12.2, 8.9), (3.8, 7.9, 5.8, 10.1), (10.2, 7.9, 12.2, 10.1)]
    pins = [("A", "INPUT", [(0.6, 9.9, 2.6, 13.7)]),
            ("B", "INPUT", [(7.0, 9.9, 9.0, 13.7)]),
            ("Y", "OUTPUT", [(13.6, 10.0, 15.4, 13.7)])]
    instances = [(gate, {gate_ports[0]: "A", gate_ports[1]: "B", gate_ports[2]: "n1",
                         "VDD": "VDD", "VSS": "VSS"}),
                 ("INVX1", {"A": "n1", "Y": "Y", "VDD": "VDD", "VSS": "VSS"})]
    return _flat_composite(layout, name, width, placements, routes, pins,
                           ["A", "B", "Y", "VDD", "VSS"], instances,
                           "module %s(input A, input B, output Y); assign Y = %s; endmodule\n" %
                           (name, function),
                           ["Flat %s + INVX1." % gate])


def build_and2(layout):
    return _flat_gate_inv(layout, "AND2X1", "NAND2X1", ["A", "B", "Y"], "A & B")


def build_or2(layout):
    return _flat_gate_inv(layout, "OR2X1", "NOR2X1", ["A", "B", "Y"], "A | B")


def build_tiehi(layout):
    width = 6.4
    placements = [("INVX1", 0, 0)]
    routes = [(0.9, 1.0, 1.9, 10.1)]
    pins = [("Y", "OUTPUT", [(4.0, 10.0, 5.8, 13.7)])]
    instances = [("INVX1", {"A": "VSS", "Y": "Y", "VDD": "VDD", "VSS": "VSS"})]
    return _flat_composite(layout, "TIEHIX1", width, placements, routes, pins,
                           ["VDD", "VSS", "Y"], instances,
                           "module TIEHIX1(output Y); assign Y = 1'b1; endmodule\n",
                           ["INVX1 with A tied to VSS."])


def build_tielo(layout):
    width = 6.4
    placements = [("INVX1", 0, 0)]
    routes = [(0.9, 13.5, 1.9, 26.0)]
    pins = [("Y", "OUTPUT", [(4.0, 10.0, 5.8, 13.7)])]
    instances = [("INVX1", {"A": "VDD", "Y": "Y", "VDD": "VDD", "VSS": "VSS"})]
    return _flat_composite(layout, "TIELOX1", width, placements, routes, pins,
                           ["VDD", "VSS", "Y"], instances,
                           "module TIELOX1(output Y); assign Y = 1'b0; endmodule\n",
                           ["INVX1 with A tied to VDD."])


def _flat_inv_parallel(layout, name, stages):
    width = 6.4 * stages
    placements = [("INVX1", 6.4 * i, 0) for i in range(stages)]
    last = 6.4 * (stages - 1)
    m2_routes = [(0.6, 9.2, last + 2.6, 10.2),
                 (3.9, 12.4, last + 5.9, 13.4)]
    vias = []
    for i in range(stages):
        vias.append((1.6 + 6.4 * i, 9.7))
        vias.append((4.9 + 6.4 * i, 12.9))
    pins = [("A", "INPUT", [(0.6, 9.9, 2.6, 13.7)]),
            ("Y", "OUTPUT", [(last + 4.0, 10.0, last + 5.8, 13.7)])]
    instances = [("INVX1", {"A": "A", "Y": "Y", "VDD": "VDD", "VSS": "VSS"})
                 for _ in range(stages)]
    return _flat_composite(layout, name, width, placements, [], pins,
                           ["A", "Y", "VDD", "VSS"], instances,
                           "module %s(input A, output Y); assign Y = ~A; endmodule\n" % name,
                           ["Parallel %d INVX1 cores with M2 A/Y buses." % stages],
                           m2_routes=m2_routes, vias=vias)


def build_nor3(layout):
    """NOR3X1 at 16.0 x 27: the dual of NAND3X1.

    NMOS is three parallel devices on one stripe (nodes alternate VSS/Y), PMOS
    is three series devices whose middle nodes stay diffusion-only. This
    replaces the 32 um NOR2+NAND2+2INV composite.
    """
    cell, spec = frame(layout, "NOR3X1", 16.0, target_width=16.0)
    rect(layout, cell, "ACT", 0.7, 1.9, 15.3, 7.9)
    rect(layout, cell, "ACT", 0.7, 18.1, 15.3, 24.1)
    rect(layout, cell, "NSD", -0.3, 1.4, 16.3, 8.4)
    rect(layout, cell, "PSD", -0.3, 17.6, 16.3, 24.6)

    for left in (2.55, 5.75, 8.95):
        polygon(layout, cell, "POLY1", [
            (left, 1.4), (left, 10.0), (left - 1.65, 10.0), (left - 1.65, 11.6),
            (left, 11.6), (left, 24.6), (left + 0.5, 24.6), (left + 0.5, 1.4)])

    for x in (1.7, 4.9, 8.1):
        contact(layout, cell, x, 10.8, metal=False)

    # NMOS: four nodes VSS / Y / VSS / Y, all contacted.
    for y in (2.8, 4.0, 5.2):
        for x in (1.5, 4.5, 7.5, 12.0):
            contact(layout, cell, x, y, metal=False)
    # Extra contacts at the top of the two Y nodes for the lower M1 route.
    contact(layout, cell, 4.5, 7.0, metal=False)
    contact(layout, cell, 12.0, 7.0, metal=False)

    # PMOS series: only the two ends are contacted; the middle nodes float.
    for y in (19.0, 20.2, 21.4):
        contact(layout, cell, 1.5, y, metal=False)
        contact(layout, cell, 12.0, y, metal=False)

    for name, strap in (("VDD", (0.6, 18, 2.4, 26)),
                        ("VSS", (0.6, 1, 2.4, 6.1)),
                        ("VSS", (6.6, 1, 8.4, 6.1))):
        rect(layout, cell, "MET1", *strap)
        spec.pins[name].rects.append(strap)

    pin(layout, cell, spec, "C", "INPUT", "MET1", [(0.6, 9.9, 2.6, 12.9)])
    pin(layout, cell, spec, "B", "INPUT", "MET1", [(3.8, 9.9, 5.8, 12.9)])
    pin(layout, cell, spec, "A", "INPUT", "MET1", [(7.0, 9.9, 9.0, 12.9)])
    pin(layout, cell, spec, "Y", "OUTPUT", "MET1", [(10.4, 10.0, 12.2, 12.9)])

    # Y: bottom-left node (4.5) and both right nodes are one net.
    rect(layout, cell, "MET1", 3.6, 1.9, 5.4, 8.9)
    rect(layout, cell, "MET1", 3.6, 7.9, 12.9, 8.9)
    rect(layout, cell, "MET1", 11.1, 1.9, 12.9, 22.3)
    rect(layout, cell, "MET1", 10.4, 8.9, 12.9, 10.9)

    spec.cdl = (".SUBCKT NOR3X1 A B C Y VDD VSS" + chr(10)
                + "MN0 Y C VSS VSS nmos4 W=6u L=0.5u" + chr(10)
                + "MN1 Y B VSS VSS nmos4 W=6u L=0.5u" + chr(10)
                + "MN2 Y A VSS VSS nmos4 W=6u L=0.5u" + chr(10)
                + "MP0 net01 C VDD VDD pmos4 W=6u L=0.5u" + chr(10)
                + "MP1 net02 B net01 VDD pmos4 W=6u L=0.5u" + chr(10)
                + "MP2 Y A net02 VDD pmos4 W=6u L=0.5u" + chr(10) + ".ENDS NOR3X1" + chr(10))
    spec.verilog = ("module NOR3X1(input A, input B, input C, output Y); "
                    "assign Y = ~(A | B | C); endmodule" + chr(10))
    spec.notes = ["Native dual of NAND3X1: parallel NMOS, series PMOS.",
                  "PMOS middle nodes net01/net02 are diffusion-only."]
    return spec


def _bus(layout, cell, xs, m1, m2, via_y, trunk):
    """Route one net with M1 pads, VIA1, 2x2 M2 pads and an M2 trunk."""
    for x in xs:
        rect(layout, cell, "MET1", x - 1, m1[0], x + 1, m1[1])
        rect(layout, cell, "VIA1", x - .4, via_y - .4, x + .4, via_y + .4)
        rect(layout, cell, "MET2", x - 1, m2[0], x + 1, m2[1])
    rect(layout, cell, "MET2", min(xs) - 1, trunk[0], max(xs) + 1, trunk[1])


def _gate_pair(layout, name, gate, port_a, port_b, function, note):
    """Two-input gate driving a multi-finger INVX2 output stage."""
    width = 19.2
    placements = [(gate, 0, 0), ("INVX2", 9.6, 0)]
    routes = [(3.8, 7.9, 11.6, 8.9), (9.8, 7.9, 11.6, 10.1)]
    pins = [("A", "INPUT", [(0.6, 9.9, 2.6, 13.7)]),
            ("B", "INPUT", [(7.0, 9.9, 9.0, 13.7)]),
            ("Y", "OUTPUT", [(13.0, 10.0, 14.8, 13.7)])]
    instances = [(gate, {port_a: "A", port_b: "B", "Y": "n1", "VDD": "VDD", "VSS": "VSS"}),
                 ("INVX2", {"A": "n1", "Y": "Y", "VDD": "VDD", "VSS": "VSS"})]
    return _flat_composite(layout, name, width, placements, routes, pins,
                           ["A", "B", "Y", "VDD", "VSS"], instances,
                           "module %s(input A, input B, output Y); assign Y = %s; endmodule" % (name, function) + chr(10),
                           [note])


def build_and2x2(layout):
    return _gate_pair(layout, "AND2X2", "NAND2X1", "A", "B", "A & B",
                      "Flat NAND2X1 + INVX2 (parallel output stage).")


def build_or2x2(layout):
    return _gate_pair(layout, "OR2X2", "NOR2X1", "A", "B", "A | B",
                      "Flat NOR2X1 + INVX2 (parallel output stage).")






def build_xor2(layout):
    """XOR = AOI21(A, B, C=NOR2(A,B)); retain the compact 25.6 um form."""
    width = 25.6
    placements = [("NOR2X1", 0, 0), ("AOI21X1", 9.6, 0)]
    routes = [
        (0.6, 8.4, 2.6, 10.2), (13.4, 8.4, 15.4, 10.4),
        (7.0, 7.9, 12.2, 8.9), (7.0, 7.9, 9.0, 10.1), (10.2, 7.9, 12.2, 10.1),
        (3.8, 11.1, 5.8, 13.1), (16.6, 11.1, 18.6, 13.1),
    ]
    # A and the shared NOR term use short MET2 links; B is a local M1 fanout.
    m2_routes = [(0.6, 8.9, 15.4, 9.9),
                 (4.3, 11.1, 5.3, 20.0), (4.3, 19.0, 18.1, 20.0),
                 (17.1, 11.1, 18.1, 20.0)]
    vias = [(1.6, 9.4), (14.4, 9.4), (4.8, 12.1), (17.6, 12.1)]
    pins = [("A", "INPUT", [(0.6, 9.9, 2.6, 13.7)]),
            ("B", "INPUT", [(7.0, 9.9, 9.0, 13.7)]),
            ("Y", "OUTPUT", [(22.6, 10.0, 24.4, 13.7)])]
    instances = [
        ("NOR2X1", {"A": "A", "B": "B", "Y": "nx", "VDD": "VDD", "VSS": "VSS"}),
        ("AOI21X1", {"A": "A", "B": "B", "C": "nx", "Y": "Y", "VDD": "VDD", "VSS": "VSS"}),
    ]
    return _flat_composite(layout, "XOR2X1", width, placements, routes, pins,
                           ["A", "B", "Y", "VDD", "VSS"], instances,
                           "module XOR2X1(input A, input B, output Y); assign Y = A ^ B; endmodule\n",
                           ["Compact full-swing NOR2/AOI21 XOR; no output inverter."],
                           m2_routes=m2_routes, vias=vias)


def build_xnor2(layout):
    """XNOR = OAI21(A, B, NAND2(A,B)); uses no output inverter."""
    width = 25.6
    placements = [("NAND2X1", 0, 0), ("OAI21X1", 9.6, 0)]
    routes = [
        (7.0, 7.9, 12.2, 8.9), (7.0, 7.9, 9.0, 10.1),
        (10.2, 7.9, 12.2, 10.1),
        (0.6, 12.9, 2.6, 16.1), (13.2, 12.9, 15.2, 16.1),
    ]
    m2_routes = [(0.6, 14.1, 15.2, 16.1),
                 (3.8, 11.1, 18.6, 13.1)]
    vias = [(1.6, 15.1), (14.2, 15.1), (4.8, 12.1), (17.6, 12.1)]
    pins = [("A", "INPUT", [(0.6, 9.9, 2.6, 13.7)]),
            ("B", "INPUT", [(7.0, 9.9, 9.0, 13.7)]),
            ("Y", "OUTPUT", [(22.6, 10.0, 24.4, 13.7)])]
    instances = [
        ("NAND2X1", {"A": "A", "B": "B", "Y": "nab", "VDD": "VDD", "VSS": "VSS"}),
        ("OAI21X1", {"A": "A", "B": "B", "C": "nab", "Y": "Y", "VDD": "VDD", "VSS": "VSS"}),
    ]
    return _flat_composite(layout, "XNOR2X1", width, placements, routes, pins,
                           ["A", "B", "Y", "VDD", "VSS"], instances,
                           "module XNOR2X1(input A, input B, output Y); assign Y = ~(A ^ B); endmodule\n",
                           ["NAND2/OAI21 identity; the NAND product is the OAI21 C input."],
                           m2_routes=m2_routes, vias=vias)


def _m3_bus(layout, cell, points, via2_y, trunk, pad_half=1.0):
    """Long net on MET3: in-band M1 pad, VIA1, M2 riser, VIA2, MET3 trunk.

    `pad_half` limits the M1 pad and M2 riser to the contacted child conductor,
    keeping the default 2.0 um pad clear of neighbouring gate pads (8.MET1.S1).
    """
    for point in points:
        x, pad_bottom = point[0], point[1]
        riser_bottom = point[2] if len(point) > 2 else pad_bottom
        half = point[3] if len(point) > 3 else pad_half
        rect(layout, cell, "MET1", x - half, pad_bottom,
             x + half, pad_bottom + 2.0)
        rect(layout, cell, "VIA1", x - .4, pad_bottom + .6, x + .4, pad_bottom + 1.4)
        rect(layout, cell, "MET2", x - half, min(riser_bottom, via2_y - 1.0),
             x + half, max(pad_bottom + 2.0, via2_y + 1.0))
        rect(layout, cell, "VIA2", x - .4, via2_y - .4, x + .4, via2_y + .4)
        rect(layout, cell, "MET3", x - 1, via2_y - 1.0, x + 1, via2_y + 1.0)
    xs = [point[0] for point in points]
    rect(layout, cell, "MET3", min(xs) - 1, trunk[0], max(xs) + 1, trunk[1])


def build_hax1(layout):
    """Shared NAND product and OAI21 parity core for HAX1."""
    width = 38.4
    placements = [("NAND2X1", 0, 0), ("OAI21X1", 9.6, 0),
                  ("INVX1", 25.6, 0), ("INVX1", 32.0, 0)]
    routes = [
        (7.0, 7.9, 12.2, 8.9), (7.0, 7.9, 9.0, 10.1),
        (10.2, 7.9, 12.2, 10.1),
        (0.6, 12.9, 2.6, 16.1), (13.2, 12.9, 15.2, 16.1),
        (22.6, 7.9, 28.2, 8.9), (22.6, 7.9, 24.4, 10.1),
        (26.2, 7.9, 28.2, 10.1),
    ]
    m2_routes = [(0.6, 14.1, 15.2, 16.1),
                 (3.8, 11.1, 34.6, 13.1)]
    vias = [(1.6, 15.1), (14.2, 15.1),
            (4.8, 12.1), (17.6, 12.1), (33.6, 11.4)]
    pins = [("A", "INPUT", [(0.6, 9.9, 2.6, 13.7)]),
            ("B", "INPUT", [(7.0, 9.9, 9.0, 13.7)]),
            ("SUM", "OUTPUT", [(29.6, 10.0, 31.4, 13.7)]),
            ("CO", "OUTPUT", [(36.0, 10.0, 37.8, 13.7)])]
    instances = [
        ("NAND2X1", {"A": "A", "B": "B", "Y": "nab", "VDD": "VDD", "VSS": "VSS"}),
        ("OAI21X1", {"A": "A", "B": "B", "C": "nab", "Y": "nxor", "VDD": "VDD", "VSS": "VSS"}),
        ("INVX1", {"A": "nxor", "Y": "SUM", "VDD": "VDD", "VSS": "VSS"}),
        ("INVX1", {"A": "nab", "Y": "CO", "VDD": "VDD", "VSS": "VSS"}),
    ]
    return _flat_composite(layout, "HAX1", width, placements, routes, pins,
                           ["A", "B", "SUM", "CO", "VDD", "VSS"], instances,
                           "module HAX1(input A, input B, output SUM, output CO); "
                           "assign SUM = A ^ B; assign CO = A & B; endmodule\n",
                           ["Shared NAND2 product feeds OAI21 XNOR parity and the carry inverter; "
                            "both outputs are full-swing inverter outputs."],
                           m2_routes=m2_routes, vias=vias)




def build_tbuf1(layout):
    """TBUFX1 at 16.0 um: native transmission gate plus EN inverter.

    The pass-gate diffusion ends before the INVX1 core.  EN reaches the NMOS
    gate and inverter input on MET1/MET2; the inverter output returns to the
    PMOS gate on MET2.
    """
    width = 16.0
    cell, spec = frame(layout, "TBUFX1", width, target_width=width)
    rect(layout, cell, "ACT", 0.5, 1.9, 9.3, 4.9)
    rect(layout, cell, "ACT", 0.5, 18.1, 9.3, 24.1)
    rect(layout, cell, "NSD", -.3, 1.4, width + .3, 5.4)
    rect(layout, cell, "PSD", -.3, 17.6, width + .3, 24.6)
    polygon(layout, cell, "POLY1", [
        (4.55, 1.4), (5.05, 1.4), (5.05, 7.8), (4.55, 7.8)])
    polygon(layout, cell, "POLY1", [
        (4.55, 24.6), (5.05, 24.6), (5.05, 15.0), (4.55, 15.0)])
    polygon(layout, cell, "POLY1", [
        (4.0, 6.1), (5.6, 6.1), (5.6, 7.7), (4.0, 7.7)])
    polygon(layout, cell, "POLY1", [
        (4.0, 15.1), (5.6, 15.1), (5.6, 16.7), (4.0, 16.7)])
    for x in (1.6, 8.0):
        for y in (3.4, 20.0):
            contact(layout, cell, x, y, metal=False)
    contact(layout, cell, 4.8, 6.9, metal=False)
    contact(layout, cell, 4.8, 15.9, metal=False)
    rect(layout, cell, "MET1", 0.7, 2.5, 2.5, 20.9)
    rect(layout, cell, "MET1", 7.1, 2.5, 8.9, 20.9)
    rect(layout, cell, "MET1", 3.8, 6.0, 5.8, 13.7)
    rect(layout, cell, "MET1", 3.8, 14.9, 5.8, 23.8)
    pin(layout, cell, spec, "A", "INPUT", "MET1", [(0.6, 10.0, 2.6, 13.7)])
    pin(layout, cell, spec, "Y", "OUTPUT", "MET1", [(7.0, 10.0, 9.0, 13.7)])
    pin(layout, cell, spec, "EN", "INPUT", "MET1", [(3.8, 10.0, 5.8, 13.7)])

    # The EN pin via escapes on the y=15.1 MET2 track to the inverter input.
    rect(layout, cell, "MET1", 10.2, 9.5, 12.2, 13.7)
    rect(layout, cell, "VIA1", 4.4, 11.7, 5.2, 12.5)
    rect(layout, cell, "MET2", 3.8, 11.1, 5.8, 13.1)
    rect(layout, cell, "VIA1", 10.8, 10.1, 11.6, 10.9)
    rect(layout, cell, "MET2", 10.2, 9.5, 12.2, 11.5)
    rect(layout, cell, "MET2", 4.3, 12.1, 5.3, 15.6)
    rect(layout, cell, "MET2", 10.7, 10.5, 11.7, 15.6)
    rect(layout, cell, "MET2", 4.3, 14.6, 11.7, 15.6)

    # ENB returns to the pass-gate PMOS gate above the pin-access channel.
    rect(layout, cell, "MET1", 2.2, 21.8, 4.2, 23.8)
    rect(layout, cell, "VIA1", 2.8, 22.4, 3.6, 23.2)
    rect(layout, cell, "MET2", 2.2, 21.8, 4.2, 23.8)
    rect(layout, cell, "MET1", 13.4, 15.0, 15.4, 17.0)
    rect(layout, cell, "VIA1", 14.0, 15.6, 14.8, 16.4)
    rect(layout, cell, "MET2", 13.4, 15.0, 15.4, 17.0)
    rect(layout, cell, "MET2", 2.7, 22.8, 14.9, 23.8)
    rect(layout, cell, "MET2", 13.9, 16.0, 14.9, 23.3)
    inv = _label_free_core(layout, "INVX1", "_INVX1_CORE_TBUF1")
    cell.insert(db.CellInstArray(inv.cell_index(), db.Trans(9600, 0)))
    spec.cdl = (".SUBCKT TBUFX1 A EN Y VDD VSS" + chr(10)
                + "X1 EN ENB VDD VSS INVX1" + chr(10)
                + "MN0 Y EN A VSS nmos4 W=3u L=0.5u" + chr(10)
                + "MP0 Y ENB A VDD pmos4 W=6u L=0.5u" + chr(10) + ".ENDS TBUFX1" + chr(10))
    spec.verilog = ("module TBUFX1(input A, input EN, output Y); "
                    "assign Y = EN ? A : 1'bz; endmodule" + chr(10))
    spec.notes = ["Native CMOS transmission gate plus EN inverter; no static EN pull."]
    return spec



















def build_tg(layout):
    """TGX1: CMOS transmission gate with separate EN/ENB pins (helper cell)."""
    cell, spec = frame(layout, "TGX1", 12.8, target_width=12.8)
    rect(layout, cell, "ACT", 0.5, 1.9, 11.6, 4.9)
    rect(layout, cell, "ACT", 0.5, 18.1, 11.6, 24.1)
    rect(layout, cell, "NSD", -.3, 1.4, 13.1, 5.4)
    rect(layout, cell, "PSD", -.3, 17.6, 13.1, 24.6)
    polygon(layout, cell, "POLY1", [
        (5.5, 1.4), (6.0, 1.4), (6.0, 7.8), (3.4, 7.8), (3.4, 6.0), (5.5, 6.0)])
    polygon(layout, cell, "POLY1", [
        (5.5, 24.6), (6.0, 24.6), (6.0, 16.8), (8.6, 16.8), (8.6, 15.0), (5.5, 15.0)])
    for x in (1.4, 10.8):
        for y in (3.4, 20.0):
            contact(layout, cell, x, y, metal=False)
    contact(layout, cell, 4.2, 6.9, metal=False)
    contact(layout, cell, 7.8, 15.9, metal=False)
    rect(layout, cell, "MET1", 0.4, 2.5, 2.4, 20.9)
    rect(layout, cell, "MET1", 9.9, 2.5, 11.7, 20.9)
    pin(layout, cell, spec, "A", "INPUT", "MET1", [(0.4, 10.0, 2.4, 13.7)])
    pin(layout, cell, spec, "Y", "OUTPUT", "MET1", [(9.9, 10.0, 11.7, 13.7)])
    rect(layout, cell, "MET1", 3.2, 6.0, 5.2, 13.7)
    pin(layout, cell, spec, "EN", "INPUT", "MET1", [(3.2, 10.0, 5.2, 13.7)])
    rect(layout, cell, "MET1", 6.8, 13.5, 8.8, 18.7)
    pin(layout, cell, spec, "ENB", "INPUT", "MET1", [(6.8, 14.9, 8.8, 16.9)])
    spec.cdl = (".SUBCKT TGX1 A EN ENB Y VDD VSS" + chr(10)
                + "MN0 Y EN A VSS nmos4 W=3u L=0.5u" + chr(10)
                + "MP0 Y ENB A VDD pmos4 W=6u L=0.5u" + chr(10) + ".ENDS TGX1" + chr(10))
    spec.verilog = ("module TGX1(input A, input EN, input ENB, output Y); "
                    "assign Y = EN ? A : 1'bz; endmodule" + chr(10))
    spec.notes = ["Transmission gate helper; EN/ENB come from the shared clock inverter."]
    return spec


def build_fax1(layout):
    """Full adder with shared parity; CO = A*~p + C*p, where p = A ^ B."""
    width = 83.2
    placements = [("XOR2X1", 0, 0), ("XOR2X1", 25.6, 0),
                  ("INVX1", 51.2, 0), ("AOI22X1", 57.6, 0),
                  ("INVX1", 76.8, 0)]
    routes = [(55.2, 10.3, 59.8, 11.2),
              (64.6, 5.3, 66.6, 9.9),
              (22.5, 9.9, 24.5, 13.1)]
    m2_routes = [(64.6, 6.1, 66.6, 9.9),
                 (64.6, 6.1, 79.4, 8.1),
                 (77.4, 6.1, 79.4, 12.4),
                 (0.6, 10.4, 2.6, 11.1)]
    vias = [(65.6, 8.9), (78.4, 11.4)]
    pins = [("A", "INPUT", [(0.6, 9.9, 2.6, 13.7)]),
            ("B", "INPUT", [(7.0, 9.9, 9.0, 13.7)]),
            ("C", "INPUT", [(32.6, 9.9, 34.6, 13.7)]),
            ("SUM", "OUTPUT", [(48.2, 10.0, 50.0, 13.7)]),
            ("CO", "OUTPUT", [(80.8, 10.0, 82.6, 13.7)])]
    instances = [
        ("XOR2X1", {"A": "A", "B": "B", "Y": "p", "VDD": "VDD", "VSS": "VSS"}),
        ("XOR2X1", {"A": "p", "B": "C", "Y": "SUM", "VDD": "VDD", "VSS": "VSS"}),
        ("INVX1", {"A": "p", "Y": "pb", "VDD": "VDD", "VSS": "VSS"}),
        ("AOI22X1", {"A": "pb", "B": "A", "C": "p", "D": "C",
                     "Y": "nco", "VDD": "VDD", "VSS": "VSS"}),
        ("INVX1", {"A": "nco", "Y": "CO", "VDD": "VDD", "VSS": "VSS"}),
    ]

    def extra(layout, cell):
        via1 = cell.shapes(layout.layer(LAYERS["VIA1"], 0))
        obsolete = [shape for shape in via1.each()
                    if shape.is_box() and shape.box ==
                    db.Box(26800, 9000, 27600, 9800)]
        for shape in obsolete:
            via1.erase(shape)
        _m3_bus(layout, cell, [(1.6, 11.1), (62.4, 11.1)],
                16.7, (15.7, 17.7))
        _m3_bus(layout, cell, [(33.6, 11.1), (74.6, 11.1)],
                13.5, (12.5, 14.5))
        _m3_bus(layout, cell, [(23.5, 11.1), (27.2, 11.1),
                              (70.2, 11.1)],
                10.3, (9.3, 11.3))
        # Route the p tap at the inverter input around its nearby MET3 riser.
        rect(layout, cell, "MET1", 51.8, 10.4, 53.8, 12.4)
        rect(layout, cell, "VIA1", 52.4, 11.0, 53.2, 11.8)
        rect(layout, cell, "MET2", 51.8, 9.3, 55.4, 12.4)
        rect(layout, cell, "VIA2", 54.0, 9.9, 54.8, 10.7)
        rect(layout, cell, "NSD", -1.3, 25.6, width + 1.3, 28.4)
        rect(layout, cell, "PSD", -1.3, -1.4, width + 1.3, 1.4)

    return _flat_composite(layout, "FAX1", width, placements, routes, pins,
                           ["A", "B", "C", "SUM", "CO", "VDD", "VSS"], instances,
                           "module FAX1(input A, input B, input C, output SUM, output CO); "
                           "assign SUM = A ^ B ^ C; "
                           "assign CO = (A & B) | (C & (A ^ B)); endmodule\n",
                           ["Shared parity feeds SUM and a static AOI22/inverter carry mux; "
                            "A, C and p use three MET3 bands."],
                           m2_routes=m2_routes, vias=vias, extra=extra)



def build_invfingers(layout, name, fingers):
    """Native multi-finger inverter: n parallel devices on one diffusion stripe.

    Nodes alternate VSS/Y (NMOS) and VDD/Y (PMOS) at a 2.6 um pad pitch; one
    poly bar joins every gate so a single contact drives the whole stack.
    """
    pitch = 2.6
    nodes = [1.3 + pitch * i for i in range(fingers + 1)]
    gates = [(nodes[i] + nodes[i + 1]) / 2.0 for i in range(fingers)]
    act_end = nodes[-1] + 1.2
    width = 3.2 * (int((nodes[-1] + 2.0) / 3.2) + (1 if (nodes[-1] + 2.0) % 3.2 else 0))
    cell, spec = frame(layout, name, width, target_width=width)

    rect(layout, cell, "ACT", 0.5, 1.9, act_end, 4.9)
    rect(layout, cell, "ACT", 0.5, 18.1, act_end, 24.1)
    rect(layout, cell, "NSD", -.3, 1.4, width + .3, 5.4)
    rect(layout, cell, "PSD", -.3, 17.6, width + .3, 24.6)
    for g in gates:
        polygon(layout, cell, "POLY1", [
            (g - 0.25, 1.4), (g + 0.25, 1.4), (g + 0.25, 24.6), (g - 0.25, 24.6)])
    polygon(layout, cell, "POLY1", [
        (0.25, 5.8), (gates[-1] + 0.25, 5.8), (gates[-1] + 0.25, 7.4), (0.25, 7.4)])

    for index, x in enumerate(nodes):
        contact(layout, cell, x, 3.4, metal=False)
        contact(layout, cell, x, 20.0, metal=False)
        if index % 2 == 0:
            rect(layout, cell, "MET1", x - 0.9, 1.0, x + 0.9, 4.9)
            rect(layout, cell, "MET1", x - 0.9, 18.1, x + 0.9, 26.0)
        else:
            rect(layout, cell, "MET1", x - 0.9, 1.9, x + 0.9, 8.5)
            rect(layout, cell, "MET1", x - 0.9, 15.5, x + 0.9, 24.1)
    contact(layout, cell, 1.3, 6.6, metal=False)

    rect(layout, cell, "MET1", 0.4, 5.7, 2.2, 7.5)
    rect(layout, cell, "MET1", 3.0, 7.5, nodes[-1] + 0.9, 8.5)
    rect(layout, cell, "MET1", 3.0, 15.5, nodes[-1] + 0.9, 16.5)
    rect(layout, cell, "MET1", 3.7, 8.5, 4.7, 15.5)
    rect(layout, cell, "MET1", 0.4, 7.5, 2.2, 10.0)
    pin(layout, cell, spec, "A", "INPUT", "MET1", [(0.4, 10.0, 2.2, 13.7)])
    pin(layout, cell, spec, "Y", "OUTPUT", "MET1", [(3.4, 10.0, 5.2, 13.7)])

    spec.cdl = ".SUBCKT %s A Y VDD VSS%s" % (name, chr(10))
    for i in range(fingers):
        spec.cdl += "MN%d Y A VSS VSS nmos4 W=3u L=0.5u%s" % (i, chr(10))
    for i in range(fingers):
        spec.cdl += "MP%d Y A VDD VDD pmos4 W=6u L=0.5u%s" % (i, chr(10))
    spec.cdl += ".ENDS %s%s" % (name, chr(10))
    spec.verilog = ("module %s(input A, output Y); assign Y = ~A; endmodule%s"
                    % (name, chr(10)))
    spec.notes = ["Native %d-finger inverter on one diffusion stripe." % fingers]
    return spec


def build_invx2(layout):
    return build_invfingers(layout, "INVX2", 2)


def build_invx4(layout):
    return build_invfingers(layout, "INVX4", 4)


def build_invx8(layout):
    return build_invfingers(layout, "INVX8", 8)



def build_tbuf2(layout):
    """TBUFX2 at 16.0 um: dual-finger transmission gate plus EN inverter.

    The pass-gate active stripe is shortened before the INVX1 core.  Both
    outer A contacts are bridged on MET2; EN directly shares the inverter input
    pin, while the ENB return stays on a clear MET1 strap.
    """
    width = 16.0
    cell, spec = frame(layout, "TBUFX2", width, target_width=width)
    rect(layout, cell, "ACT", 0.5, 1.9, 9.2, 4.9)
    rect(layout, cell, "ACT", 0.5, 18.1, 9.2, 24.1)
    rect(layout, cell, "NSD", -.3, 1.4, width + .3, 5.4)
    rect(layout, cell, "PSD", -.3, 17.6, width + .3, 24.6)
    # Separate N/P gate bars retain EN and ENB polarity.
    for left in (2.95, 6.15):
        polygon(layout, cell, "POLY1", [
            (left, 1.4), (left + 0.5, 1.4), (left + 0.5, 9.8), (left, 9.8)])
        polygon(layout, cell, "POLY1", [
            (left, 14.6), (left + 0.5, 14.6), (left + 0.5, 24.6), (left, 24.6)])
    polygon(layout, cell, "POLY1", [
        (2.95, 8.2), (13.05, 8.2), (13.05, 9.8), (2.95, 9.8)])
    polygon(layout, cell, "POLY1", [
        (2.95, 14.6), (11.6, 14.6), (11.6, 16.2), (2.95, 16.2)])
    for x, left in ((1.6, 0.6), (4.8, 3.8), (8.0, 7.0)):
        for y in (3.4, 20.0):
            contact(layout, cell, x, y, metal=False)
        rect(layout, cell, "MET1", left, 1.9, left + 2.0, 24.1)
    contact(layout, cell, 10.8, 15.4, metal=False)
    rect(layout, cell, "MET1", 9.9, 14.5, 11.7, 16.5)
    pin(layout, cell, spec, "A", "INPUT", "MET1", [(0.6, 10.0, 2.6, 13.7)])
    pin(layout, cell, spec, "Y", "OUTPUT", "MET1", [(3.8, 10.0, 5.8, 13.7)])
    pin(layout, cell, spec, "EN", "INPUT", "MET1", [(10.2, 10.0, 12.2, 13.7)])

    # A shares both ends of the two-finger diffusion stripe.
    rect(layout, cell, "MET2", 0.6, 5.5, 9.0, 6.5)
    for x in (1.6, 8.0):
        rect(layout, cell, "VIA1", x - 0.4, 5.6, x + 0.4, 6.4)
        rect(layout, cell, "MET2", x - 1.0, 5.0, x + 1.0, 7.0)
    # The relocated inverter output returns to the PMOS control bar.
    rect(layout, cell, "MET1", 9.9, 16.0, 15.4, 17.2)
    inv = _label_free_core(layout, "INVX1", "_INVX1_CORE_TBUF2")
    cell.insert(db.CellInstArray(inv.cell_index(), db.Trans(9600, 0)))
    spec.cdl = (".SUBCKT TBUFX2 A EN Y VDD VSS" + chr(10)
                + "MN0 Y EN A VSS nmos4 W=3u L=0.5u" + chr(10)
                + "MP0 Y ENB A VDD pmos4 W=6u L=0.5u" + chr(10)
                + "MN1 A EN Y VSS nmos4 W=3u L=0.5u" + chr(10)
                + "MP1 A ENB Y VDD pmos4 W=6u L=0.5u" + chr(10)
                + "MN2 ENB EN VSS VSS nmos4 W=3u L=0.5u" + chr(10)
                + "MP2 ENB EN VDD VDD pmos4 W=6u L=0.5u" + chr(10)
                + ".ENDS TBUFX2" + chr(10))
    spec.verilog = ("module TBUFX2(input A, input EN, output Y); "
                    "assign Y = EN ? A : 1'bz; endmodule" + chr(10))
    spec.notes = ["Two pass gates on one shared-diffusion stripe sharing EN/ENB."]
    return spec



_Q_PADS = {30.6: (29.6, 10.0, 31.4, 13.7), 40.0: (39.0, 9.9, 41.0, 13.7)}
_N1_PADS = {4.8: (3.8, 10.0, 5.8, 13.7), 11.2: (10.2, 9.9, 12.2, 13.7),
            27.2: (26.2, 9.9, 28.2, 13.7)}
_N2_PADS = {14.4: (13.4, 10.0, 15.4, 13.7), 43.2: (42.2, 9.9, 44.2, 13.7)}
_QB_PADS = {24.0: (23.0, 9.9, 25.0, 13.7), 46.5: (45.6, 10.0, 47.4, 13.7)}


def _via_rise(layout, cell, pad, x, band_lo):
    """Lift a MET1 pin-band pad to a MET3 band in the upper (routing) half.

    No MET1 is drawn above the pad: the VIA1 sits inside the pad, and a MET2
    riser carries the net up to the band. That keeps every new MET1 shape inside
    the pad's own y range, so no 0.8 um same-net gap is ever created.
    """
    x1, y1, x2, y2 = pad
    if x2 - x1 < 2.0:
        grow = (2.0 - (x2 - x1)) / 2.0
        x1, x2 = x1 - grow, x2 + grow
    rect(layout, cell, "MET1", x1, y1, x2, y2)
    rect(layout, cell, "VIA1", x - 0.4, 11.7, x + 0.4, 12.5)
    rect(layout, cell, "MET2", x - 1.0, 11.1, x + 1.0, band_lo + 1.6)
    rect(layout, cell, "VIA2", x - 0.4, band_lo + 0.6, x + 0.4, band_lo + 1.4)
    rect(layout, cell, "MET3", x - 1.0, band_lo, x + 1.0, band_lo + 2.0)


def _via_stack(layout, cell, pad, x, band_lo):
    """Connect a MET1 pad to a MET3 band through VIA1 / MET2 island / VIA2.

    The MET1 strap is the union of the pad and a 2.0 um column around x, so it
    always overlaps the pad instead of leaving a sub-0.8 um gap. VIA1 sits below
    VIA2, and the MET2 island stays inside the band's own row.
    """
    x1, y1, x2, y2 = pad
    rect(layout, cell, "MET1", min(x1, x - 1.0), min(y1, band_lo - 1.4),
         max(x2, x + 1.0), max(y2, band_lo + 0.8))
    rect(layout, cell, "VIA1", x - 0.4, band_lo - 0.6, x + 0.4, band_lo + 0.2)
    rect(layout, cell, "MET2", x - 1.0, band_lo - 0.8, x + 1.0, band_lo + 1.6)
    rect(layout, cell, "VIA2", x - 0.4, band_lo + 0.6, x + 0.4, band_lo + 1.4)
    rect(layout, cell, "MET3", x - 1.0, band_lo, x + 1.0, band_lo + 2.0)


def build_mux2(layout):
    """Native MUX2X1 at 22.4 um with shared output diffusion.

    A-Y-B diffusion stripes share Y in both transistor rows.  Opposite
    PMOS/NMOS select polarities are routed through MET2; the external pins stay
    on real MET1 pads aligned with the library's site access tracks.
    """
    width = 22.4
    cell, spec = frame(layout, "MUX2X1", width, target_width=width)
    rect(layout, cell, "ACT", 0.5, 1.9, 15.3, 4.9)
    rect(layout, cell, "ACT", 0.5, 18.1, 15.3, 24.1)
    rect(layout, cell, "NSD", -.3, 1.4, width + .3, 5.4)
    rect(layout, cell, "PSD", -.3, 17.6, width + .3, 24.6)
    for x in (5.2, 11.2):
        polygon(layout, cell, "POLY1", [
            (x - 0.25, 1.4), (x + 0.25, 1.4), (x + 0.25, 9.8), (x - 0.25, 9.8)])
        polygon(layout, cell, "POLY1", [
            (x - 0.25, 14.6), (x + 0.25, 14.6), (x + 0.25, 24.6), (x - 0.25, 24.6)])
    for x in (5.2, 11.2):
        for y in (6.9, 15.9):
            polygon(layout, cell, "POLY1", [
                (x - 0.8, y - 0.8), (x + 0.8, y - 0.8),
                (x + 0.8, y + 0.8), (x - 0.8, y + 0.8)])

    # Both device rows have A-Y-B order, so the common output is native Y
    # diffusion rather than two separately routed TGX1 output pins.
    for x in (1.4, 8.0, 14.4):
        contact(layout, cell, x, 3.4, metal=False)
        contact(layout, cell, x, 20.0, metal=False)
    for x in (5.2, 11.2):
        contact(layout, cell, x, 6.9, metal=False)
        contact(layout, cell, x, 15.9, metal=False)

    # The A strap narrows between its legal contact landings to clear the SB
    # VIA1 pad; Y and B retain full-width diffusion contact straps.
    rect(layout, cell, "MET1", 0.5, 2.5, 2.3, 4.3)
    rect(layout, cell, "MET1", 0.6, 4.2, 1.4, 19.2)
    rect(layout, cell, "MET1", 0.5, 19.1, 2.3, 20.9)
    rect(layout, cell, "MET1", 7.1, 2.5, 8.9, 20.9)
    rect(layout, cell, "MET1", 13.5, 2.5, 15.3, 20.9)
    # S gates: NMOS at x=5.2 and PMOS at x=11.2.
    rect(layout, cell, "MET1", 4.2, 6.0, 6.2, 13.7)
    rect(layout, cell, "MET1", 10.2, 12.2, 12.2, 18.5)
    # SB gates: NMOS at x=11.2 and PMOS at x=5.2.
    rect(layout, cell, "MET1", 10.2, 6.0, 12.2, 9.4)
    rect(layout, cell, "MET1", 3.2, 15.0, 6.2, 18.5)

    pin(layout, cell, spec, "A", "INPUT", "MET1", [(0.6, 10.0, 2.6, 13.7)])
    pin(layout, cell, spec, "S", "INPUT", "MET1", [(3.8, 10.0, 5.8, 13.7)])
    pin(layout, cell, spec, "Y", "OUTPUT", "MET1", [(7.0, 10.0, 9.0, 13.7)])
    pin(layout, cell, spec, "B", "INPUT", "MET1", [(13.4, 10.0, 15.4, 13.7)])

    # S from its MET1 pin reaches the PMOS gate and INVX1 input.  The route
    # stays above the data-pin access band.
    rect(layout, cell, "VIA1", 4.4, 11.7, 5.2, 12.5)
    rect(layout, cell, "MET2", 3.8, 11.1, 5.8, 13.1)
    rect(layout, cell, "VIA1", 10.8, 12.8, 11.6, 13.6)
    rect(layout, cell, "MET1", 10.2, 12.2, 12.2, 14.2)
    rect(layout, cell, "MET2", 10.2, 12.2, 12.2, 14.2)
    rect(layout, cell, "VIA1", 17.2, 10.1, 18.0, 10.9)
    rect(layout, cell, "MET1", 16.6, 9.5, 18.6, 11.5)
    rect(layout, cell, "MET2", 16.6, 9.5, 18.6, 11.5)
    rect(layout, cell, "MET2", 4.3, 12.1, 5.3, 15.1)
    rect(layout, cell, "MET2", 10.7, 13.2, 11.7, 15.1)
    rect(layout, cell, "MET2", 17.1, 10.5, 18.1, 15.1)
    rect(layout, cell, "MET2", 4.3, 14.1, 18.1, 15.1)
    # SB joins the NMOS gate to the inverter output and returns to the PMOS gate.
    rect(layout, cell, "VIA1", 10.8, 7.8, 11.6, 8.6)
    rect(layout, cell, "MET1", 10.2, 7.2, 12.2, 9.2)
    rect(layout, cell, "MET2", 10.2, 7.2, 12.2, 9.2)
    rect(layout, cell, "MET2", 10.2, 6.5, 21.3, 7.5)
    rect(layout, cell, "VIA1", 2.8, 16.8, 3.6, 17.6)
    rect(layout, cell, "MET1", 2.2, 16.2, 4.2, 18.2)
    rect(layout, cell, "MET2", 2.2, 16.2, 4.2, 18.2)
    rect(layout, cell, "MET2", 2.7, 17.2, 3.7, 23.5)
    rect(layout, cell, "MET2", 2.7, 22.5, 21.3, 23.5)
    rect(layout, cell, "VIA1", 20.4, 15.6, 21.2, 16.4)
    rect(layout, cell, "MET1", 19.8, 15.0, 21.8, 17.0)
    rect(layout, cell, "MET2", 19.8, 15.0, 21.8, 17.0)
    rect(layout, cell, "MET2", 20.3, 6.5, 21.3, 23.5)

    inv = _label_free_core(layout, "INVX1", "_INVX1_CORE_MUX2")
    cell.insert(db.CellInstArray(inv.cell_index(), db.Trans(16000, 0)))
    spec.cdl = (".SUBCKT MUX2X1 S A B Y VDD VSS" + chr(10)
                + "MN0 Y S A VSS nmos4 W=3u L=0.5u" + chr(10)
                + "MP0 Y SB A VDD pmos4 W=6u L=0.5u" + chr(10)
                + "MN1 Y SB B VSS nmos4 W=3u L=0.5u" + chr(10)
                + "MP1 Y S B VDD pmos4 W=6u L=0.5u" + chr(10)
                + "X1 S SB VDD VSS INVX1" + chr(10) + ".ENDS MUX2X1" + chr(10))
    spec.verilog = ("module MUX2X1(input S, input A, input B, output Y); "
                    "assign Y = S ? A : B; endmodule" + chr(10))
    spec.notes = ["Native two-TG mux with shared Y diffusion and one select inverter."]
    return spec


def build_bufx4(layout):
    """BUFX4 at 22.4 um: INVX1 input stage driving a 4-finger inverter."""
    return _stage2(layout, "BUFX4", "INVX1", "INVX4", 0.0, 6.4, 22.4,
                   [(0.6, 9.9, 2.6, 13.7)], [(9.8, 10.0, 11.6, 13.7)])


def build_clkbuf2(layout):
    """CLKBUFX2 at 16.0 um: INVX1 input stage driving a 2-finger inverter."""
    return _stage2(layout, "CLKBUFX2", "INVX1", "INVX2", 0.0, 6.4, 16.0,
                   [(0.6, 9.9, 2.6, 13.7)], [(9.8, 10.0, 11.6, 13.7)])


def build_clkbuf4(layout):
    """CLKBUFX4 at 25.6 um: 2-finger input stage driving a 4-finger inverter."""
    return _stage2(layout, "CLKBUFX4", "INVX2", "INVX4", 0.0, 9.6, 25.6,
                   [(0.4, 9.9, 2.2, 13.7)], [(13.0, 10.0, 14.8, 13.7)])


def _stage2(layout, name, first, second, x0, x1, width, pin_a, pin_y):
    routes = [(4.0, 7.9, 8.6, 8.9)] if x1 == 6.4 else [(3.4, 7.9, 11.8, 8.9)]
    return _flat_composite(layout, name, width, [(first, x0, 0), (second, x1, 0)],
                           routes,
                           [("A", "INPUT", pin_a), ("Y", "OUTPUT", pin_y)],
                           ["A", "Y", "VDD", "VSS"],
                           [(first, {"A": "A", "Y": "n1", "VDD": "VDD", "VSS": "VSS"}),
                            (second, {"A": "n1", "Y": "Y", "VDD": "VDD", "VSS": "VSS"})],
                           "module %s(input A, output Y); assign Y = A; endmodule" % name + chr(10),
                           ["Two-stage buffer sized for its drive strength."])



def build_oai22_native(layout):
    """OAI22X1 at 19.2 um: native 8-device compound gate.

    PMOS is one stripe VDD-A-n1-B-Y-C-n2-D-VDD (two series pairs in parallel).
    NMOS is two islands, Y-n3-Y for the A/B parallel pair and n3-VSS-n3 for the
    C/D pair, joined at n3 on MET2. Gate x positions are shared by both
    diffusion types, so each poly bar drives one PMOS and one NMOS device.
    """
    width = 19.2
    cell, spec = frame(layout, "OAI22X1", width, target_width=width)
    rect(layout, cell, "ACT", 0.7, 1.9, 8.9, 7.9)
    rect(layout, cell, "ACT", 9.9, 1.9, 18.1, 7.9)
    rect(layout, cell, "ACT", 0.7, 18.1, 17.9, 24.1)
    rect(layout, cell, "NSD", -.3, 1.4, width + .3, 8.4)
    rect(layout, cell, "PSD", -.3, 17.6, width + .3, 24.6)
    for left in (3.15, 6.35, 11.95, 15.15):
        polygon(layout, cell, "POLY1", [
            (left, 1.4), (left + 0.5, 1.4), (left + 0.5, 24.6), (left, 24.6)])
    # Gate stubs into the pin band.
    polygon(layout, cell, "POLY1", [(0.5, 10.0), (3.15, 10.0), (3.15, 11.6), (0.5, 11.6)])
    polygon(layout, cell, "POLY1", [(4.3, 10.0), (6.35, 10.0), (6.35, 11.6), (4.3, 11.6)])
    polygon(layout, cell, "POLY1", [(12.45, 10.0), (13.7, 10.0), (13.7, 11.6), (12.45, 11.6)])
    polygon(layout, cell, "POLY1", [(14.7, 10.0), (17.0, 10.0), (17.0, 11.6), (14.7, 11.6)])
    for x, y in ((1.3, 10.8), (5.1, 10.8), (12.9, 10.8), (15.6, 10.8)):
        contact(layout, cell, x, y, metal=False)
    # NMOS node pads.
    for x in (1.8, 5.0, 8.0, 10.9, 13.8, 16.9):
        contact(layout, cell, x, 3.4, metal=False)
    rect(layout, cell, "MET1", 0.9, 1.9, 2.7, 9.1)
    rect(layout, cell, "MET1", 4.0, 1.9, 6.0, 7.3)
    rect(layout, cell, "MET1", 9.9, 1.9, 11.9, 7.3)
    rect(layout, cell, "MET1", 12.9, 1.0, 14.7, 7.3)
    rect(layout, cell, "MET1", 15.9, 1.9, 17.9, 7.3)
    # PMOS contacts: only VDD (both ends) and Y.
    for x in (1.9, 8.0, 16.9):
        contact(layout, cell, x, 20.0, metal=False)
    rect(layout, cell, "MET1", 0.9, 18.1, 2.9, 26.0)
    rect(layout, cell, "MET1", 15.9, 18.1, 17.9, 26.0)
    rect(layout, cell, "MET1", 7.1, 1.9, 8.9, 22.4)
    # Y left node bridges to the Y strap above the diffusion.
    rect(layout, cell, "MET1", 0.9, 8.1, 8.9, 9.1)
    # n3 jumper on MET2 from the island-1 middle to both island-2 ends.
    rect(layout, cell, "MET2", 4.0, 5.3, 6.0, 7.3)
    rect(layout, cell, "MET2", 9.9, 5.3, 11.9, 7.3)
    rect(layout, cell, "MET2", 15.9, 5.3, 17.9, 7.3)
    rect(layout, cell, "MET2", 4.0, 5.8, 17.9, 6.8)
    for x in (5.0, 10.9, 16.9):
        rect(layout, cell, "VIA1", x - .4, 5.9, x + .4, 6.7)
    pin(layout, cell, spec, "A", "INPUT", "MET1", [(0.4, 9.9, 2.2, 13.7)])
    pin(layout, cell, spec, "B", "INPUT", "MET1", [(4.2, 9.9, 6.0, 13.7)])
    pin(layout, cell, spec, "C", "INPUT", "MET1", [(12.0, 9.9, 13.8, 13.7)])
    pin(layout, cell, spec, "D", "INPUT", "MET1", [(14.6, 9.9, 16.6, 13.7)])
    pin(layout, cell, spec, "Y", "OUTPUT", "MET1", [(7.1, 9.9, 8.9, 13.7)])
    spec.cdl = (".SUBCKT OAI22X1 A B C D Y VDD VSS" + chr(10)
                + "MN0 n3 A Y VSS nmos4 W=6u L=0.5u" + chr(10)
                + "MN1 Y B n3 VSS nmos4 W=6u L=0.5u" + chr(10)
                + "MN2 VSS C n3 VSS nmos4 W=6u L=0.5u" + chr(10)
                + "MN3 n3 D VSS VSS nmos4 W=6u L=0.5u" + chr(10)
                + "MP0 n1 A VDD VDD pmos4 W=6u L=0.5u" + chr(10)
                + "MP1 Y B n1 VDD pmos4 W=6u L=0.5u" + chr(10)
                + "MP2 n2 C Y VDD pmos4 W=6u L=0.5u" + chr(10)
                + "MP3 VDD D n2 VDD pmos4 W=6u L=0.5u" + chr(10) + ".ENDS OAI22X1" + chr(10))
    spec.verilog = ("module OAI22X1(input A, input B, input C, input D, output Y); "
                    "assign Y = ~((A | B) & (C | D)); endmodule" + chr(10))
    spec.notes = ["Native OAI22: PMOS single stripe of two series pairs, NMOS two islands."]
    return spec

def build_aoi22(layout):
    """Native 8-transistor AOI22 compound gate at 19.2 x 27 um."""
    width = 19.2
    cell, spec = frame(layout, "AOI22X1", width, target_width=width)
    rect(layout, cell, "ACT", 0.7, 1.9, 8.9, 7.9)
    rect(layout, cell, "ACT", 9.9, 1.9, 18.1, 7.9)
    rect(layout, cell, "ACT", 0.7, 18.1, 8.9, 24.1)
    rect(layout, cell, "ACT", 9.9, 18.1, 18.1, 24.1)
    rect(layout, cell, "NSD", -.3, 1.4, width + .3, 8.4)
    rect(layout, cell, "PSD", -.3, 17.6, width + .3, 24.6)
    for left in (3.15, 6.35, 11.95, 15.15):
        polygon(layout, cell, "POLY1", [
            (left, 1.4), (left + 0.5, 1.4), (left + 0.5, 24.6), (left, 24.6)])
    polygon(layout, cell, "POLY1", [(0.5, 10.0), (3.15, 10.0),
                                    (3.15, 11.6), (0.5, 11.6)])
    polygon(layout, cell, "POLY1", [(4.3, 10.0), (6.35, 10.0),
                                    (6.35, 11.6), (4.3, 11.6)])
    polygon(layout, cell, "POLY1", [(12.45, 10.0), (13.7, 10.0),
                                    (13.7, 11.6), (12.45, 11.6)])
    polygon(layout, cell, "POLY1", [(14.7, 10.0), (17.0, 10.0),
                                    (17.0, 11.6), (14.7, 11.6)])
    for x in (1.3, 5.1, 12.9, 15.6):
        contact(layout, cell, x, 10.8, metal=False)
    for x in (1.8, 8.0, 10.9, 16.9):
        contact(layout, cell, x, 3.4, metal=False)
    for x in (1.8, 5.0, 8.0, 10.9, 13.8, 16.9):
        for y in (20.0, 21.2, 22.4):
            contact(layout, cell, x, y, metal=False)

    # NMOS has two independent series pairs; PMOS has two parallel pairs
    # joined in series through n1.
    for name, strap in (("VDD", (0.9, 18.1, 2.9, 26.0)),
                        ("VDD", (7.1, 18.1, 8.9, 26.0)),
                        ("VSS", (0.9, 1.0, 2.7, 8.5)),
                        ("VSS", (9.9, 1.0, 11.9, 8.5))):
        rect(layout, cell, "MET1", *strap)
        spec.pins[name].rects.append(strap)
    rect(layout, cell, "MET1", 7.1, 1.9, 8.9, 10.1)
    rect(layout, cell, "MET1", 15.9, 1.9, 17.9, 7.3)
    rect(layout, cell, "MET1", 4.0, 17.0, 6.0, 25.0)
    rect(layout, cell, "MET1", 9.9, 17.0, 11.9, 25.0)
    rect(layout, cell, "MET1", 15.9, 17.0, 17.9, 25.0)
    rect(layout, cell, "MET1", 12.9, 14.1, 14.9, 23.3)
    rect(layout, cell, "MET1", 7.1, 13.3, 8.9, 16.1)
    pin(layout, cell, spec, "A", "INPUT", "MET1", [(0.4, 9.9, 2.2, 13.7)])
    pin(layout, cell, spec, "B", "INPUT", "MET1", [(4.2, 9.9, 6.0, 13.7)])
    pin(layout, cell, spec, "C", "INPUT", "MET1", [(12.0, 9.9, 13.8, 13.1)])
    pin(layout, cell, spec, "D", "INPUT", "MET1", [(14.6, 9.9, 18.6, 13.1)])
    pin(layout, cell, spec, "Y", "OUTPUT", "MET1", [(7.1, 9.9, 8.9, 13.7)])

    # Join the two NMOS pull-down branches, then carry their common Y node
    # around the gate stripes to the PMOS output and the pin.
    rect(layout, cell, "MET2", 7.0, 5.8, 17.9, 6.8)
    rect(layout, cell, "MET2", 7.0, 14.1, 14.8, 16.1)
    rect(layout, cell, "MET2", 4.0, 23.0, 17.9, 25.0)
    for x, y in ((8.0, 6.3), (16.9, 6.3),
                 (8.0, 15.1), (13.8, 15.1),
                 (5.0, 24.0), (10.9, 24.0), (16.9, 24.0)):
        rect(layout, cell, "VIA1", x - 0.4, y - 0.4, x + 0.4, y + 0.4)
        rect(layout, cell, "MET1", x - 1.0, y - 1.0, x + 1.0, y + 1.0)
        rect(layout, cell, "MET2", x - 1.0, y - 1.0, x + 1.0, y + 1.0)

    spec.cdl = (".SUBCKT AOI22X1 A B C D Y VDD VSS\n"
                "MN0 n1 A VSS VSS nmos4 W=6u L=0.5u\n"
                "MN1 Y B n1 VSS nmos4 W=6u L=0.5u\n"
                "MN2 n2 C VSS VSS nmos4 W=6u L=0.5u\n"
                "MN3 Y D n2 VSS nmos4 W=6u L=0.5u\n"
                "MP0 n3 A VDD VDD pmos4 W=6u L=0.5u\n"
                "MP1 VDD B n3 VDD pmos4 W=6u L=0.5u\n"
                "MP2 n3 C Y VDD pmos4 W=6u L=0.5u\n"
                "MP3 n3 D Y VDD pmos4 W=6u L=0.5u\n.ENDS AOI22X1\n")
    spec.verilog = ("module AOI22X1(input A, input B, input C, input D, output Y); "
                    "assign Y = ~((A & B) | (C & D)); endmodule\n")
    spec.notes = ["Native 8-device AOI22; series NMOS product branches and "
                  "series-connected parallel PMOS pairs."]
    return spec



def build_cells(layout, source_root=None):
    return [build_nand2(layout), build_nor2(layout), build_nand3(layout), build_invx2(layout), build_invx4(layout), build_invx8(layout), build_aoi21(layout), build_oai21(layout), build_bufx2(layout), build_bufx4(layout), build_and2(layout), build_or2(layout), build_clkbuf1(layout), build_clkbuf2(layout), build_clkbuf4(layout), build_nor3(layout), build_and2x2(layout), build_or2x2(layout), build_aoi22(layout), build_oai22_native(layout), build_xor2(layout), build_xnor2(layout), build_hax1(layout), build_fax1(layout), build_tbuf1(layout), build_tbuf2(layout), build_tg(layout), build_mux2(layout), build_tiehi(layout), build_tielo(layout),
                    build_fill(layout, "FILLX1", 3.2),
                    build_fill(layout, "FILLX2", 6.4),
                    build_fill(layout, "FILLX3", 9.6),
                    build_fill(layout, "FILLX4", 12.8)]
