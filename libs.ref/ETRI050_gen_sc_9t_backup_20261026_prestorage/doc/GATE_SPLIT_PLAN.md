# 9T LVS repair plan (2026-10-25)

State: 30 of 36 logic cells match the shipped CDL. Six remain. Fixed so far: `AOI22X1` (MET2 crossing over the n2 strap),
`TBUFX2` (gate split plus flat CDL plus ENB route moved off the VDD strap),
`LATCHX1` (feedback node moved to a MET2 band at y=22.1..24.1),
`DFFPOSX1` (master clock and master-Q fanouts moved to MET2 at y=8.6..10.6).
A CDL-expansion scope bug was fixed at the same time: child ports wired to a
net internal to the enclosing instance now inherit that instance prefix. This document records the geometry facts that constrain the
fix so the work is not rediscovered from scratch.

## Class A: transmission-gate cells (7)

`MUX2X1` and `DFFPOSX1`, `DFFNEGX1`, `DFFSRX1`, `LATCHSRX1` (parent fanout).

### Mechanism

In `frame()` a gate column is one continuous POLY1 stripe from y=1.4 to y=24.6:
it crosses both the NMOS and the PMOS active area. That is correct for an
inverter (both gates are the same node) and wrong for a transmission gate,
where the NMOS gate is EN and the PMOS gate is ENB. `build_mux2` and
`build_tbuf2` additionally draw each control bar from x=2.55 across both
stripes, so EN and ENB (MUX: S and SB) are one net. Extraction confirms it:

```text
MUX2X1 : M$3 2 2 1 1   M$4 2 2 6 6     # node 2 = S, gate shorted to drain
```

### Required change

Split every pass-gate column into an NMOS segment (y=1.4..9.0) and a PMOS
segment (y=15.4..24.6), each with its own poly pad and contact, then drive the
NMOS segment with EN and the PMOS segment with ENB.

### Why it is not a coordinate edit

Each segment needs a 0.6 um contact plus a 1.8 x 1.8 um MET1 pad (0.6 square
contact, 0.6 enclosure). In the current floorplan every horizontal band that
could host those pads is occupied:

| Band | Occupant |
|---|---|
| y=1.9..20.9 | full-height MET1 straps A (x 0.4..2.4), Y (3.3..5.3), B (6.3..8.3), S (9.1..10.9); free gaps are 0.8..1.0 um wide |
| y=8.1..10.0 | the same straps; a pad needs 1.8 um |
| y=11.1..14.5 | M2 risers of the MET3 fanout (`_m3_bus`) |
| y=10.0..13.7 | pin pads, already the gate pad column |

So the straps must first be jogged on MET2 around the new gate-pad band (three
nets x two vias per cell), or the pass-gate columns must move to a cell edge
where one side is free. Either way the cell is re-floorplanned; the transistor
widths and the 27 um height do not change.

Downstream cells (`LATCHX1`, `DFFPOSX1`, `DFFNEGX1`, `DFFSRX1`) instantiate
`TGX1`/`LATCHX1` through `_label_free_core`, so fixing the pass-gate primitive
propagates to them; each still needs its own scan after the change.

### Newly measured constraint for the DFF family

`TGX1` already splits its gate columns, so the failure inside `LATCHX1`,
`DFFPOSX1`, `DFFNEGX1` and `DFFSRX1` is at the parent level: the pass-gate data
node A is a full-height MET1 strap (y=2.5..20.9) inside every copied latch, and
the parent fanouts at y=7.9..8.9 cross it. `LATCHX1` is fixed; its MET2 feedback
bus now occupies y=22.1..24.1, so a parent must route either above y=25.2 or use
the free band below y=12.1, and must not reuse 22.1..24.1.

### Reference-CDL caveat

`MUX2X1` ships a hierarchical CDL (`X1 ... INVX1`); a flat layout can never
match it. Its reference must be flattened before PASS/FAIL means anything.
`TBUFX2` was flattened as part of its fix.

## Class B: long fanout across a Y strap (2)

`FAX1`, `HAX1`. `AOI22X1` was in this class and is fixed.

### Mechanism

A top-level MET1 route crosses a sub-cell Y strap. In `AOI22X1` the n3-to-
inverter link at y=14.6..15.6 crossed the second product term Y strap at
x=23..24, tying n3 to n2. Fix: keep only short MET1 pads and span the crossing
on MET2 (vias at x=14.0 and x=30.4, bus y=14.1..16.1, 2.0 um tall so each via
gets its 0.6 enclosure).

### Remaining constraints

- `HAX1`: the A fanout from the pin pad to the second gate crosses the first
  gate Y strap (x=3.8..4.8, y=6.9..22.2). The only free MET2 band is y<=10.1
  (M2 risers of the M3 buses start at 11.1), and a 2.0 um bus there needs the
  MET1 pad down to 8.5, which violates the 0.8 um spacing to the Y pin pad that
  ends at 7.9. Fix by moving the M3 `_m3_bus` risers up, or by shortening the
  Y pin pad; both are floorplan edits.
- `FAX1`: route (68.0,14.6)-(82.6,15.6) spans 14.6 um across the OR2X1 and
  AND2X1 columns. Same treatment: short MET1 pads plus a MET2 crossing, with
  the M3 riser band re-budgeted.

## Verification loop

```sh
make sc9t-generate                      # candidate views
# per-cell DRC + LVS on the candidate, then install and re-derive the ledger:
make sc9t-ledger                        # rewrites verification.json from runs
```

`tools/sc9t_ledger.py` refuses to inherit any earlier claim: it runs 40 single-
cell DRC, 36 KLayout LVS against the shipped CDL, and a 3200 lateral + 1600
stacked row matrix, then writes `PHYSICAL_CHECKS_FAILING` if anything fails.

## Area consequence

`AOI22X1` stays at 35.2 um (1.65x the 12T cell) after the fix; the repair did not
change width. Class A/B repairs must not widen cells to buy legality. If a
correct pass gate cannot fit 22.4/19.2 um within the current strap plan, the
cell needs the strap re-floorplan, not extra sites.


## LATCHSRX1: MET1 is cut by POLY (measured 2026-10-25)

The KLayout LVS deck extracts `PIPCAP` from MET1 over POLY1, so its connectivity
region is `MET1 - POLY1`, not plain MET1. Measured on the core:

```text
NAND3X1 MET1 polygons              6
NAND3X1 MET1 - POLY1 pieces       22      (pads shrink 2.00 -> 1.95 um)
```

Consequence: an MET1 wire that crosses a poly stripe is cut into pieces. The n2
net of LATCHSRX1 was carried by `(13.4, 14.6, 44.2, 15.6)`, which crosses every
gate stripe in the cell, so n2 was never connected - the extracted netlist showed
the g2 output as the same node as its own source.

Moving n2 to MET2 with a VIA1 on each of its two pads fixed that net:

```text
before   M$6 12 6 6      drain 12 (n2), gate 6 == source 6 (n1)
after    M$3 6 14 8      n2 appears as the internal node 14
```

## Remaining LATCHSRX1 defect

g2 (`NAND2X1` at x = 9.6) still shorts its A gate (n1) to the core output
diffusion, because the composite route `(16.6, 6.9, 18.6, 10.4)` runs from the A
pad down into the diffusion band and lands on the Y diffusion contact:

```text
M$6 12 6 6     gate 6 == source 6
```

Fix: that route has to stop at y = 9.9, and n1 must reach g2's A pad through the
MET3 n1 bus, whose tap list (currently 4.8 / 11.2 / 27.2) must gain x = 17.6.
The same shape appears in every composite that taps a NAND2 Y with a short MET1
stub, so it is worth checking `(7.0, 6.9, 9.0, 10.4)` at the same time.
