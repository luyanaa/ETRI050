#!/usr/bin/env python3
"""Layer-versus-layer comparison for the ETRI 0.5um PDK.

Equivalent in intent to Calibre LVL: XOR the same GDS layer in a reference
and a test layout and report every non-empty difference.

Usage:
  python3 etri_05um_lvl.py --ref ref.gds --test test.gds [--top CELL]

Requires the KLayout Python module (klayout.db).
"""
import argparse
import sys

try:
    import klayout.db as db
except ImportError as exc:  # pragma: no cover
    sys.exit("klayout.db is required; run under the KLayout/PDK environment: %s" % exc)

LAYERS = [
    (0, "CHIPBOUNDARY"), (1, "KEY"), (2, "NWELL"), (3, "PWELL"),
    (4, "HNWELL"), (5, "HPWELL"), (6, "DWELL"), (7, "DNWELL"),
    (8, "DPWELL"), (11, "ACT"), (12, "POLY1"), (13, "POLY2"),
    (14, "NSD"), (15, "PSD"), (16, "FVTN"), (17, "FVTP"),
    (18, "VTN"), (19, "VTP"), (20, "NHRI"), (21, "PHRI"),
    (22, "NPI"), (23, "PPI"), (24, "NDRIFT"), (25, "PDRIFT"),
    (26, "ESDI"), (27, "TGOX"), (28, "JISO"), (29, "TISO"),
    (31, "CONT"), (32, "MET1"), (33, "VIA1"), (34, "MET2"),
    (35, "VIA2"), (36, "MET3"), (37, "PAD"),
    (41, "POLY1TXT"), (42, "MET1TXT"), (44, "MET2TXT"),
    (46, "MET3TXT"), (47, "PADTXT"), (48, "TEXT"),
    (51, "RES"), (52, "ESD"), (53, "CAP"), (54, "HVMS"),
    (55, "HVMA"), (56, "BJT"), (57, "DIODE"), (58, "NODRC"),
    (59, "ESDD"), (60, "LVSD"),
    (100, "DUMMY0"), (101, "DUMMY1"), (102, "DUMMY2"), (103, "DUMMY3"),
    (104, "DUMMY4"), (105, "DUMMY5"), (106, "DUMMY6"), (107, "DUMMY7"),
    (108, "DUMMY8"), (109, "DUMMY9"),
]


def top_cell_name(ly, requested):
    if requested:
        cell = ly.cell(requested)
        if cell is None:
            raise SystemExit("top cell %r not found" % requested)
        return cell.name
    tops = list(ly.top_cells())
    if len(tops) != 1:
        raise SystemExit("layout has %d top cells; pass --top" % len(tops))
    return tops[0].name


def region(ly, cell, layer, datatype=0):
    li = ly.find_layer(layer, datatype)
    if li is None:
        return db.Region()
    r = db.Region(cell.begin_shapes_rec(li))
    r.merge()
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--test", required=True)
    ap.add_argument("--top", default=None)
    ap.add_argument("--datatype", type=int, default=0)
    args = ap.parse_args()

    ref = db.Layout()
    ref.read(args.ref)
    test = db.Layout()
    test.read(args.test)
    rtop = top_cell_name(ref, args.top)
    ttop = top_cell_name(test, args.top)
    if rtop != ttop:
        raise SystemExit("top cell mismatch: %s vs %s" % (rtop, ttop))

    rc = ref.cell(rtop)
    tc = test.cell(ttop)
    total = 0
    for num, name in LAYERS:
        a = region(ref, rc, num, args.datatype)
        b = region(test, tc, num, args.datatype)
        x = a.xor(b)
        n = x.count()
        if n:
            total += n
            bb = x.bbox()
            print("%3d %-14s XOR %6d  bbox=%s" % (num, name, n, bb))
    if total:
        print("FAIL: %d layer differences" % total)
        return 1
    print("PASS: no layer differences")
    return 0


if __name__ == "__main__":
    sys.exit(main())
