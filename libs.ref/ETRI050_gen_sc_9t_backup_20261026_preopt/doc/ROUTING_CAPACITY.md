# Routing capacity of the 9T frame (measured 2026-10-25)

This note records why the last six cells cannot be closed by moving one or two
shapes. It is the quantitative basis for the remaining work.

## The pin band leaves three usable vertical channels

Inside a 9T cell the signal pads live in y = 9.9..13.7. Two contact rows cut
that region and its surroundings into bands where a VIA1/VIA2 can legally sit
(0.6 um to the nearest CONT, 0.6 um enclosure on both metals):

| CONT row | y range |
|---|---|
| gate contacts | 10.5..11.1 |
| PMOS source/drain contacts | 18.6..21.6 |
| NMOS source/drain contacts | 2.5..5.5 |

So the legal via bands are:

```text
band A   y ~ 12.4..13.2   pin-band tap (VIA1) and MET3 crossing (VIA2)
band B   y ~ 15.2..16.0   MET3 crossing (VIA2 centre 15.6)
band C   y ~ 23.4..24.2   MET3 crossing (VIA2 centre 23.8)
```

A horizontal route on MET1 or MET2 at any other y either lands on a CONT row or
breaks the 0.8 um MET1 spacing to the pin pads. `_m3_bus` risers additionally
consume MET2 columns between y = 11.1 and 17.8.

Each band can carry **two** independent nets, one on MET2 and one on MET3,
because the two layers do not interact. The binding constraint is then the
*vertical* risers: within one band, two nets need two x columns at least 2.0 um
apart (1.0 um wire plus 1.0 um spacing), and a VIA1 and a VIA2 on the same net
need 0.6 um between their edges.

## Consequence per cell

- **LATCHSRX1** has four long nets whose x spans overlap pairwise:
  `n1` 3.8..28.2, `n2` 13.4..44.2, `Q` 29.6..41.0, `QB` 45.6..24.0. Four
  pairwise-overlapping nets need four tracks, and only three y bands exist, so
  two of them must share a band on different layers (for example `n1` on MET2
  and `n2` on MET3 at y ~ 12.8). That is legal; what makes it hard by hand is
  that each net then needs two riser columns 2.0 um apart inside the same band,
  and the pin-band pads are only 1.8 um wide. The cell is routable but needs an
  assignment search, not a coordinate nudge. Re-ordering the gates alone does
  not remove the pairwise overlap: `Q`/`QB` form a cross-coupled loop, so one of
  them must always cross the other gate.
- **MUX2X1** has only two long nets (`S`, `SB`) but each must reach both gate
  columns. At 22.4 um the gaps between the A/Y/B straps are 1.0 um, narrower
  than the 1.8 um MET1 pad a contact needs. The 28.8 um version widens the gaps
  to 5.0 um, which fits two 2.8 um pads per gap; the remaining constraint is
  that the two risers of `S` and `SB` must not share the same x column, which
  needs the second crossing layer at the far column.
- **HAX1 / FAX1** spend both MET3 bands on their own `_m3_bus` trunks and their
  +-1.0 um VIA2 pads, leaving no 4 um clear band for a crossing.
- **DFFSRX1** instantiates LATCHSRX1, so it inherits the limit above.

## What would actually close them

1. A real channel router that assigns every net to one of the three bands and
   resolves conflicts by moving *gate placements* (netlist-order search), not by
   hand.
2. Or a taller frame: one extra track pair (10T / 30 um) adds a fourth band and
   makes LATCHSRX1-class cells routable at the same widths.
3. Or a different LATCHSRX1 decomposition (for example two 2-input gates plus a
   NAND3 output stage) so the cross-coupled loop no longer wraps a whole gate.

Options 1 and 2 change the frame contract and need explicit approval; option 3
keeps the 27 um row but changes the cell's transistor count.

## Per-gate-pad budget (measured while rebuilding MUX2X1)

A gate pad must host a 0.6 um contact and one 0.8 um VIA1, each with 0.6 um of
MET1 around it, and the contact must sit 0.6 um from the via. Minimum width:

```text
0.6 (edge) + 0.6 (CONT) + 0.6 (gap) + 0.8 (VIA1) + 0.6 (edge) = 3.2 um
```

With the A/Y/B straps at their minimal 2.0 um width and 0.8 um MET1 spacing, the
free gap is `5.0 um` in the 28.8 um MUX and `3.4 um` in the 22.4 um one. Only the
28.8 um gap fits one contact plus one via.

Adding a second via on the same pad needs `0.6 + 0.6 + 0.8 + 0.6 + 0.8 + 0.6 =
4.0 um`, which does not fit; therefore each gate pad changes layer exactly once.
`S` and `SB` then need two different x columns per gate column, and those two
columns must be 1.0 um apart, which in turn forces the contact and via to sit on
opposite sides of the pad. That is the constraint the hand layout kept breaking:
one side of the pad then violates the 0.8 um MET1 spacing to the A or B strap.

Closing MUX2X1 therefore needs either a 5.8 um gap (three extra sites, outside
the +2 budget) or a router that can place the contact and via asymmetrically
inside the pad and verify the spacing numerically.

## Track solver result (2026-10-25)

`tools/sc9t_track_solver.py` assigns every net to a horizontal track on MET2 or
MET3 and checks three rules: track pitch 1.0 um on the same layer, co-track nets
must have disjoint x spans, and risers of different nets need 1.0 um in x where
their y extents overlap. It also rejects a track whose VIA2 centre would land on
a diffusion contact row.

```text
tracks with a legal VIA2 centre: 2 of 4
   MET2 y=11.4..13.4 centre 12.4: legal
   MET3 y=14.4..16.4 centre 15.4: legal
   MET3 y=17.4..19.4 centre 18.4: VIA2 blocked by PMOS source/drain contacts
   MET3 y=20.4..22.4 centre 21.4: VIA2 blocked by the same row

LATCHSRX1 four nets: NO legal assignment over the two usable tracks
```

LATCHSRX1 needs four tracks because its four long nets overlap pairwise, and the
frame provides only two tracks whose VIA2 site is legal. No re-ordering changes
this: the cross-coupled `Q`/`QB` pair always makes at least one net span the
whole cell.

The same count applies to `DFFSRX1`, which instantiates LATCHSRX1, and to the
four-gate `FAX1`. `MUX2X1` has only two long nets and therefore fits the track
count, but needs a 5.6 um strap gap, i.e. 32.0 um width (+3 sites).

### Correction: two layers per band double the track count

The two bands below the gate-contact row (y ~ 6.5..9.9) were omitted from the
first solver run. Each band carries one MET2 and one MET3 track, so the frame
actually offers these tracks:

```text
y 7.0..9.0    MET2, MET3
y 11.4..13.4  MET2, MET3
y 14.4..16.4  MET3
y 22.6..24.6  MET2, MET3
```

With that list the solver finds a legal assignment for all four LATCHSRX1 nets at
the existing 51.2 um width, no widening:

```text
n1  MET3 7.0..9.0    risers 4.0, 10.4, 26.4
n2  MET2 7.0..9.0    risers 13.6, 42.4
Q   MET3 11.4..13.4  risers 29.8, 39.2
QB  MET2 11.4..13.4  risers 45.6, 23.2
```

So LATCHSRX1 is routable; what remains is placing the VIA1/VIA2 pairs inside the
pads without stacking them (each pad needs 2.4..2.6 um of M2 for a VIA1 plus a
VIA2 with 0.6 um between them). FAX1 and DFFSRX1 inherit the same method.

MUX2X1 needs a 5.6 um strap gap, i.e. 32.0 um width; +3 sites is now authorised.
Its remaining difficulty is that both long nets must reach the select inverter
pads, and a 1.8..2.0 um inverter pad can host only one via, so each inverter link
has to stay on a single metal layer while the two gate-crossing links use MET2
and MET3 in the two low bands.

A contact does not have to share the vias' row: the gate contact can sit on the
poly pad at y=8.4/16.0 while a MET1 strap carries it up to y=12.8, where the
5+ um gap easily holds a VIA1 plus a VIA2 with 0.6 um between them. That removes
the "one via per pad" limit for the *gate* pads (it still applies to the
inverter pads, whose MET1 is fixed).

## The MET2 island rule (measured 2026-10-25)

Changing to MET3 at a gate pad always needs a small MET2 island between the
VIA1 and the VIA2. That island is 2.0 um wide and must keep 1.0 um from any
other MET2 shape, so it cannot coexist with another net's MET2 track that spans
its x, at any y.

Consequence for LATCHSRX1's four nets (spans n1 3.8..28.2, n2 13.4..44.2,
Q 29.6..41.0, QB 23.0..47.4):

```text
one MET2 net n1  -> MET3 islands for n2 (13.9) and QB (23.8) fall inside it
one MET2 net Q   -> MET3 islands for n2 (42.7) and QB (46.0) fall inside it
one MET2 net n2  -> MET3 island for n1 (26.4) falls inside it
one MET2 net QB  -> MET3 island for n1 (26.4) falls inside it
two MET2 nets    -> the union is wider, so at least two islands still collide
```

Every assignment forces a MET2 island into another net's MET2 span, which is a
hard short. This matches the empirical result: the hand layout of that plan
stopped at 12 DRC items, all in `8.MET1.S1`/`9.VIA1.W`, and never reached LVS.

So LATCHSRX1, DFFSRX1 and FAX1 (four pairwise-overlapping nets) need either one
more legal track band (taller frame) or a different cell decomposition. Their
widths do not matter: the limit is vertical.

## Vertical budget with the VDD straps counted (final measurement)

The child NAND gates put a MET1 VDD strap at y = 18.0..26.0 in every gate
column. With 0.8 um MET1 spacing that removes y = 17.2..18.0 from any M1 strap
and y = 17.6..18.6 from any via row, so the bands that survive for a
pad-to-MET3 transition are:

```text
band 1  y  6.4..8.4    (below the gate contact row at 10.5..11.1)
band 2  y 11.4..13.4   (MET2 only; a MET3 island would touch band 3)
band 3  y 14.4..16.4   (island must stay below the VDD strap)
band 4  y 22.6..24.6   (above the PMOS contacts)
```

LATCHSRX1 needs four tracks for four pairwise-overlapping nets, and band 2 can
only carry MET2 because a MET3 island there would sit inside band 3's own row.
That leaves three usable transition bands plus one MET2 track, which is exactly
four - but the M1 straps needed for bands 3 and 4 must cross the gate pad rows,
and each crossing re-introduces the 0.8 um same-net gap rule that the DRC deck
does not waive. Three hand layouts got to 12, 35 and 41 items respectively and
none reached LVS.

Conclusion (unchanged, now with the strap interaction counted): LATCHSRX1,
DFFSRX1 and FAX1 need one more vertical band, i.e. a 10T row. `MUX2X1` needs
two tracks only but its S net has four terminals; `HAX1` needs its two MET3
trunks moved to MET2 so the MET3 crossing band is free.

## Why no width helps the remaining five cells (final arithmetic)

A gate strap that must change from MET1 to MET3 carries a VIA1 and a VIA2 side
by side. With NSPL's 0.6 um enclosures and 0.6 um via-to-via spacing:

```text
one strap (CONT + VIA1 + VIA2)          3.40 um
two such straps inside one strap gap    7.60 um
```

A two-gate column needs two straps in one gap, because the NMOS and PMOS halves
of that column belong to different control nets. The gaps actually available:

```text
22.4 um cell   1.00 um
28.8 um cell   5.00 um
32.0 um cell   5.80 um   (the +3 site budget)
```

So `MUX2X1` would need a strap gap of 7.6 um, i.e. roughly 35.6 um width
(+5 sites), not +3. `HAX1` has the same structure with five nets. And
`LATCHSRX1`/`DFFSRX1`/`FAX1` need a fourth vertical band that does not exist
between the gate-contact row and the VDD strap.

Conclusion: the five remaining cells cannot be closed inside the 27 um frame at
any width allowed by the current budget. They need either a 10T row (one more
band, and 3.0 um more strap height per gap) or a cell decomposition with at most
two long nets.

## 18T: composing 9T cores is not enough (measured 2026-10-25)

An 18T prototype of LATCHSRX1 was generated by keeping the four 9T gate cores in
the lower half and using y = 28..52 as routing space, with four MET3 tracks at
y = 29 / 32 / 35 / 38. The frame itself is correct - the cell boundary measures
51.2 x 54.0 um, the middle VDD rail is at 27 and both VSS rails at 0 and 54.

The cell still showed 17 DRC items, all `8.MET1.S1`, around y = 13.9. A
shape-by-shape comparison against the installed 9T cell shows the tall MET1
straps are identical in both runs (18 shapes above 5 um, same coordinates), so
they come from the child cores, not from the new routing:

```text
1.00 18.00 2.80 26.00    child VDD strap, stops at y=26
3.80  6.90 4.80 22.20    child output strap, stops at y=22.2
```

Inside an 18T cell those straps sit exactly where the routing half begins, and
they leave a 1 um step to the middle rail at 27. Composing 9T cores therefore
trades the 27 um routing problem for a strap-extent problem.

Conclusion: the five remaining cells must be drawn directly on the 18T frame -
devices in the lower half, VDD strap taken to y=27, output straps clipped at the
device rows, and the upper half reserved for MET2/MET3. That also removes the
0.1..0.2 um same-net step that reaches the DRC as `8.MET1.S1`.
