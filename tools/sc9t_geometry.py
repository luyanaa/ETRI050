"""Geometry and view contract for ETRI050 experimental 9T/18T cells.

The file is importable both from the librelane nix-shell (klayout.db) and from
KLayout's embedded Python (pya), so the generator can be exercised on a host
that only has the KLayout binary. Lengths are microns; the GDS database grid is
1 nm.

Height is a per-cell property. A single-height 9T cell is 27 um; a
double-height 18T cell spans two 9T rows (54 um) and uses the middle VDD rail
plus outer VSS rails. The 18T helper is deliberately geometry-only for
mixed-height frame validation; implemented DFFs use single-height 9T rows.
No real 18T logic cell is qualified.
"""
from __future__ import annotations
from dataclasses import dataclass, field

try:  # nix-shell / python with the KLayout module
    import klayout.db as db
except ImportError:  # KLayout's embedded Python
    import pya as db

HEIGHT = 27.0
SITE = 3.2
NWELL_BOTTOM = 13.7
LAYERS = {"NWELL": 2, "ACT": 11, "POLY1": 12, "NSD": 14, "PSD": 15,
          "CONT": 31, "MET1": 32, "VIA1": 33, "MET2": 34, "VIA2": 35,
          "MET3": 36, "BOUNDARY": 235}
TEXT = {"MET1": 42, "MET2": 44, "MET3": 46}


@dataclass
class Pin:
    direction: str
    layer: str
    rects: list[tuple[float, float, float, float]]


@dataclass
class CellSpec:
    name: str
    width: float
    height: float = HEIGHT
    pins: dict[str, Pin] = field(default_factory=dict)
    cdl: str = ""
    verilog: str = ""
    target_width: float | None = None
    notes: list[str] = field(default_factory=list)
    physical_only: bool = False


def box(coords):
    return db.Box(*(round(value * 1000) for value in coords))


def rect(layout, cell, layer, *coords):
    number = LAYERS.get(layer, layer)
    cell.shapes(layout.layer(number, 0)).insert(box(coords))


def polygon(layout, cell, layer, points):
    number = LAYERS.get(layer, layer)
    cell.shapes(layout.layer(number, 0)).insert(db.Polygon([
        db.Point(round(x * 1000), round(y * 1000)) for x, y in points]))


def label(layout, cell, layer, name, x, y):
    cell.shapes(layout.layer(TEXT[layer], 0)).insert(db.Text(
        name, db.Trans(round(x * 1000), round(y * 1000))))


def pin(layout, cell, spec, name, direction, layer, rects, label_all=True):
    spec.pins[name] = Pin(direction, layer, list(rects))
    for coords in rects:
        rect(layout, cell, layer, *coords)
    # Label every disjoint pin shape by default. A double-height VSS pin has two
    # rails; both need a label. A multi-rectangle Y net only needs one label.
    for coords in (rects if label_all else rects[:1]):
        x1, y1, x2, y2 = coords
        label(layout, cell, layer, name, (x1 + x2) / 2, (y1 + y2) / 2)


def contact(layout, cell, x, y, metal=True):
    """0.6-um contact centered at x/y, optionally with its 0.6-um M1 enclosure."""
    rect(layout, cell, "CONT", x - .3, y - .3, x + .3, y + .3)
    if metal:
        rect(layout, cell, "MET1", x - .9, y - .9, x + .9, y + .9)


def via(layout, cell, x, y):
    """Non-stacked 0.8-um VIA1 with 0.6-um enclosure on both metals."""
    rect(layout, cell, "VIA1", x - .4, y - .4, x + .4, y + .4)
    for metal in ("MET1", "MET2"):
        rect(layout, cell, metal, x - 1, y - 1, x + 1, y + 1)


def frame(layout, name, width, height=HEIGHT, target_width=None):
    """Single-height frame: VSS rail at y=0, VDD rail at y=height.

    The VDD rail is centered on the row boundary (height-1 .. height+1), the
    top N+ tap is centered on it, and NWELL extends 1.4 um beyond the boundary.
    This matches the vendor 12T convention and makes MX row mirroring legal.
    No 0/0 CHIPBOUNDARY is drawn: the vendor 12T cells carry only 235.
    All 9T cells, including fillers, share the same well floor. Different
    depths leave illegal notches beside one- and two-site filler gaps.
    """
    if abs(width / SITE - round(width / SITE)) > 1e-9:
        raise ValueError("cell width is not an integer site count")
    cell = layout.create_cell(name)
    spec = CellSpec(name, width, height=height, target_width=target_width)
    rect(layout, cell, "BOUNDARY", 0, 0, width, height)
    rect(layout, cell, "NWELL", -1.3, NWELL_BOTTOM, width + 1.3, height + 1.4)
    rect(layout, cell, "ACT", -.8, -.9, width + .8, .9)
    rect(layout, cell, "PSD", -1.3, -1.4, width + 1.3, 1.4)
    rect(layout, cell, "ACT", -.8, height - .9, width + .8, height + .9)
    rect(layout, cell, "NSD", -1.3, height - 1.4, width + 1.3, height + 1.4)
    for x in (1.3, width - 1.3):
        contact(layout, cell, x, 0, metal=False)
        contact(layout, cell, x, height, metal=False)
    pin(layout, cell, spec, "VDD", "INOUT", "MET1",
        [(-.9, height - 1, width + .9, height + 1)])
    pin(layout, cell, spec, "VSS", "INOUT", "MET1", [(-.9, -1, width + .9, 1)])
    return cell, spec


def frame18t(layout, name, width, target_width=None):
    """Geometry-only double-height (18T) frame for mixed-row experiments.

    Rails: VSS at 0, VDD at 27, VSS at 54. The NWELL spans the union of the
    two mirrored 9T wells (13.7 .. 40.3). There are no devices; this is a
    placement/DRC/LEF fixture, not a DFF.
    """
    if abs(width / SITE - round(width / SITE)) > 1e-9:
        raise ValueError("cell width is not an integer site count")
    height = 2 * HEIGHT
    nwell_bottom = NWELL_BOTTOM
    nwell_top = 2 * HEIGHT - NWELL_BOTTOM
    cell = layout.create_cell(name)
    spec = CellSpec(name, width, height=height, target_width=target_width)
    rect(layout, cell, "BOUNDARY", 0, 0, width, height)
    rect(layout, cell, "NWELL", -1.3, nwell_bottom, width + 1.3, nwell_top)
    # bottom P+ substrate tap
    rect(layout, cell, "ACT", -.8, -.9, width + .8, .9)
    rect(layout, cell, "PSD", -1.3, -1.4, width + 1.3, 1.4)
    # middle N+ well tap on the shared VDD rail
    rect(layout, cell, "ACT", -.8, HEIGHT - .9, width + .8, HEIGHT + .9)
    rect(layout, cell, "NSD", -1.3, HEIGHT - 1.4, width + 1.3, HEIGHT + 1.4)
    # top P+ substrate tap
    rect(layout, cell, "ACT", -.8, height - .9, width + .8, height + .9)
    rect(layout, cell, "PSD", -1.3, height - 1.4, width + 1.3, height + 1.4)
    for x in (1.3, width - 1.3):
        contact(layout, cell, x, 0, metal=False)
        contact(layout, cell, x, HEIGHT, metal=False)
        contact(layout, cell, x, height, metal=False)
    pin(layout, cell, spec, "VSS", "INOUT", "MET1",
        [(-.9, -1, width + .9, 1), (-.9, height - 1, width + .9, height + 1)])
    pin(layout, cell, spec, "VDD", "INOUT", "MET1",
        [(-.9, HEIGHT - 1, width + .9, HEIGHT + 1)])
    return cell, spec
