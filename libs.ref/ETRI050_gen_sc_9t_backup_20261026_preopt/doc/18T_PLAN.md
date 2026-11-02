# 18T cell plan (2026-10-25)

Purpose: the five remaining cells cannot be routed in the 27 um frame (see
`ROUTING_CAPACITY.md`). An 18T row gives a second 27 um of vertical space and a
middle VDD rail, so they are rebuilt as 54 um cells while every 9T cell keeps its
current geometry.

## Row contract (already implemented and exported)

```text
height      54 um
rails       VSS y=0, VDD y=27, VSS y=54  (each +-1 um)
NWELL       y = 16.7 .. 37.3
LEF SITE    core18  3.2 x 54      (SITE core stays 3.2 x 27)
```

`_flat_composite(..., height=54)` draws the boundary, well and rails; the LEF
writer picks `SITE core18` from `CellSpec.height`. Both are exercised: the 18T
prototype boundary measured 51.2 x 54.0.

## Direct-draw rule

Do **not** place 9T gate cores inside an 18T cell. Their MET1 straps are sized
for 27 um (VDD stops at 26, output straps reach 22.2) and collide with the
routing half. Draw the devices directly with:

| Element | Extent |
|---|---|
| NMOS ACT | y 1.9 .. 7.9 |
| PMOS ACT | y 18.1 .. 24.1 |
| VDD strap | y 24.1 .. 27.0 (ends on the middle rail) |
| VSS strap | y 0 .. 1.9 |
| output (Y) strap | y 1.9 .. 24.1 only |
| upper half 28 .. 52 | routing only (MET2 / MET3) |

## LATCHSRX1 routing plan (51.2 x 54)

Gate placement and pin x positions are unchanged from the 9T cell:

```text
g1 NAND2 @0     A 0.6-2.6   B 7.0-9.0    Y 3.8-5.8
g2 NAND2 @9.6   A 10.2-12.2 B 16.6-18.6  Y 13.4-15.4
g3 NAND3 @19.2  C 19.8-21.8 B 23.0-25.0  A 26.2-28.2  Y 29.6-31.4
g4 NAND3 @35.2  C 35.8-37.8 B 39.0-41.0  A 42.2-44.2  Y 45.6-47.4
```

Four MET3 tracks in the upper half, each 2.0 um tall with 1.0 um spacing:

```text
n1  y 29-31   risers 4.8, 11.2, 27.2
n2  y 33-35   risers 14.4, 43.2
Q   y 37-39   risers 30.6, 40.0
QB  y 41-43   risers 24.0, 46.5
```

Each riser is VIA1 inside the pin-band pad (y 11.7..12.5), a 2.0 um MET2 column
up to the band, VIA2 at the band centre. VSS-to-top-rail strap at x 49.2..51.0
from y 0 to 54, clear of g4.Y (45.6..47.4) by 1.8 um.

## Performance policy (agreed)

- Output stages (Q, SUM/CO, MUX Y, DFF Q): double the drive, Wn 3 -> 6 and
  Wp 6 -> 12, which fits because the PMOS row still sits inside NWELL.
- Internal storage nodes (n1, n2, QB in LATCHSRX1): keep Wn 3 / Wp 6. Enlarging
  them would only add junction capacitance on the cross-coupled pair.
- Record every W change in `doc/STATUS.md` next to the width table.

## Order of work

1. LATCHSRX1 (unblocks DFFSRX1).
2. DFFSRX1: same devices, master/slave across the two halves.
3. HAX1 / FAX1: five and four nets, same four-track template.
4. MUX2X1: two nets only, so the upper half also leaves room for the select
   inverter as a second device row.

## Measured results (2026-10-25, LATCHSRX1 prototype)

### Frame

`_flat_composite(height=54)` now draws the boundary, NWELL 16.7..37.3, a
full-width VDD rail at y = 26..28 and a full-width VSS rail at y = -1..1. There
is **no** VSS rail at y = 54. Measured consequence of adding one: it is an
unconnected second net, and the MET2 column that tied it down (x = 18.2..20.2,
VIA1 at y = 0 and y = 54, placed in the only CONT-free channel of the bottom
band) made the extractor merge `EN` into `VSS`:

```text
* pin EN,VSS          <- with the tie column
* pin VSS / * pin EN  <- without it, both rails still drawn
```

Via-only connectivity (`connect(MET1, VIA1)`, `connect(VIA1, MET2)`) cannot
explain that merge, and no VIA1/VIA2/CONT lies inside the column footprint other
than the two tie vias. Open issue; do not re-add the top rail until it is
understood.

### Lift envelope (all four rules are enforced by the deck)

| Rule | Value | Consequence |
|---|---|---|
| `9.VIA1.E1` | VIA1 -> MET1 >= 0.6 | pad at least 2.2 x 2.0 centred on the via |
| `9.VIA1.E3` | VIA1 -> MET2 >= 0.6 | MET2 riser must start 0.6 below the via |
| `11.VIA2.E1` | VIA2 -> MET2 >= 0.6 | riser must reach `band + 2.2`, not `band + 1.6` |
| `10.MET2.bad1` | every MET2 shape needs a via | keep the two MET2 pads at y = 7.9 |

### The 13.9 barrier

`NAND3X1` carries its own MET1 at **y = 13.9..14.9** over the relative span
3.6..12.9 (the C-gate distribution), and its Y strap spans y = 1.9..22.3.
NET1 spacing is 0.8, so every lift pad must stop at **y = 13.1**. That is why
the n2 pad of the old composite route `(42.2, 12.4, 44.2, 15.6)` is invalid: it
crosses the core's 13.9 metal and shorts n2 to the C distribution. The extracted
netlist proves it:

```text
M$3 5 5 9 1 nmos4     gate node 5 == drain node 5   (gate tied to its own node)
```

This is the same defect that fails LATCHSRX1 in the 9T library, so fixing it
fixes both widths.

### What is already clean

With three MET3 bands (n1 at 29, n2 at 33, QB at 41) and one MET2 track for Q at
y = 11.1..13.1, LATCHSRX1 on the 18T row reaches **DRC 0** at 51.2 x 54.0. LVS
still fails on the node short above, not on the routing.
