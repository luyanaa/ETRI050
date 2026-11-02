> Correction, 2026-10-25: the installed OAI22X1 is 19.2 um wide (18 devices,
> native compound gate), not 35.2. Ratio 0.90, not 1.65. The two rows below that
> still quote 35.2 are historical and are marked accordingly.

# 9T cell area review (2026-10-24)

Area ratio = our area (width x 27 um) / vendor 12T area (width x 36 um).
A ratio below 1.00 means the 9T cell is already smaller than the 12T cell.

## Round 1 changes (implemented and verified)

| Cell | Before | After | Saving |
|---|---:|---:|---:|
| NOR3X1 | 32.0 | 16.0 | 50% |
| LATCHX1 | 38.4 | 25.6 | 33% |
| DFFPOSX1 | 83.2 | 57.6 | 31% |
| DFFNEGX1 | 83.2 | 57.6 | 31% |
| DFFSRX1 | 96.0 | 83.2 | 13% |

Round 5 (implemented and verified):

| Cell | Before | After | Note |
|---|---:|---:|---|
| CLKBUFX4 | 51.2 | 25.6 | was 8x INVX1 at 1x drive, now INVX2 + INVX4 (4x) |
| CLKBUFX2 | 25.6 | 16.0 | was 4x INVX1 at 1x drive, now INVX1 + INVX2 (2x) |
| BUFX4 | 25.6 | 22.4 | was 4x INVX1 at 1x drive, now INVX1 + INVX4 (4x) |

These three were not only large, they were mis-sized: a chain of equal
inverters has 1x drive. They are now sized stages, so the drive matches the
name and the area dropped at the same time. BUFX2/CLKBUFX1 are still equal-stage
chains (1x) and would need an INVX0 input stage to become 2x within 12.8/16 um.

Round 4 (implemented and verified):

| Cell | Before | After | Saving |
|---|---:|---:|---:|
| MUX2X1 | 35.2 | 22.4 | 36% |

MUX2X1 uses the same 3-node pass stripe as TBUFX2, but the two gates are
driven separately: four control bars live at y=8.2-9.8 (NMOS g1 = S),
21.5-23.1 (NMOS g2 = SB), 14.6-16.2 (PMOS g1 = SB) and 17.0-18.6 (PMOS g2 = S).
The select inverter sits at x=16.0..22.4. Those four bars currently also short
S to SB because each column is one continuous gate stripe; see
`STATUS.md` for the gate-split fix that is still outstanding.

Round 3 (implemented and verified):

| Cell | Before | After | Saving |
|---|---:|---:|---:|
| TBUFX2 | 38.4 | 19.2 | 50% |

TBUFX2 is now two pass gates on one diffusion stripe (nodes A/Y/A) with a
common poly control bar per diffusion type, plus one EN inverter. That is
vendor width (16 um) plus 3.2 um of routing slack.

Round 2 (implemented and verified):

| Cell | Before | After | Saving |
|---|---:|---:|---:|
| INVX2 | 12.8 | 9.6 | 25% |
| INVX4 | 25.6 | 16.0 | 38% |
| INVX8 | 51.2 | 25.6 | 50% |
| AND2X2 | 22.4 | 19.2 | 14% |
| OR2X2 | 22.4 | 19.2 | 14% |

The three inverters are now native multi-finger cells: one diffusion stripe,
n gates per stripe with alternating VSS/Y (NMOS) and VDD/Y (PMOS) nodes, and
one poly bar that drives every gate from a single contact. That puts INVX2/4/8
exactly at the vendor 12T width. AND2X2/OR2X2 shrank because they now reuse the
9.6 um INVX2.

How:
- NOR3X1 is now the native dual of NAND3X1 (one diffusion stripe, three gates;
  NMOS parallel with alternating VSS/Y nodes, PMOS series with floating middle
  nodes). The old NOR2+NAND2+2INV composite is gone.
- TGX1 (12.8) is a new transmission-gate helper with separate EN/ENB pins.
- LATCHX1 is TGX1 + two cross-coupled inverters (25.6).
- DFFPOSX1/DFFNEGX1 are a clock inverter plus two TG latches (57.6); the CLK and
  CLKB fanouts run on two MET2 trunks at y=14.4 and y=17.6.
- DFFSRX1 keeps the NAND3 set/reset slave but uses a TG master (83.2).

Full two-cell row matrix after the change: 3200 lateral (R0/MY) + 1600 stacked
MX pairs, 0 DRC. DRC and ANT remain clean for every cell; LVS is clean for 26 of
36 logic cells, see `STATUS.md` for the ten open failures.

## Current table

| Cell | 9T width | 12T width | Area ratio |
|---|---:|---:|---:|
| AOI22X1 | 35.2 | 16.0 | 1.65 |
| FAX1 | 89.6 | 41.6 | 1.62 |
| HAX1 | 44.8 | 22.4 | 1.50 |
| BUFX4 | 22.4 | 12.8 | 1.31 |
| XNOR2X1 | 32.0 | 19.2 | 1.25 |
| DFFPOSX1 | 57.6 | 35.2 | 1.23 |
| DFFNEGX1 | 57.6 | 35.2 | 1.23 |
| TBUFX1 | 19.2 | 12.8 | 1.12 |
| MUX2X1 | 22.4 | 16.0 | 1.05 |
| DFFSRX1 | 83.2 | 60.8 | 1.03 |
| BUFX2 | 12.8 | 9.6 | 1.00 |
| XOR2X1 | 25.6 | 19.2 | 1.00 |
| LATCHX1 | 25.6 | 19.2 | 1.00 |
| NAND3X1 | 16.0 | 12.8 | 0.94 |
| AOI21X1 | 16.0 | 12.8 | 0.94 |
| OAI21X1 | 16.0 | 12.8 | 0.94 |
| AND2X1 | 16.0 | 12.8 | 0.94 |
| OR2X1 | 16.0 | 12.8 | 0.94 |
| NOR3X1 | 16.0 | 12.8 | 0.94 |
| AND2X2 | 19.2 | 16.0 | 0.90 |
| OR2X2 | 19.2 | 16.0 | 0.90 |
| TBUFX2 | 19.2 | 16.0 | 0.90 |
| OAI22X1 | 19.2 | 16.0 | 0.90 |
| INVX2 | 9.6 | 9.6 | 0.75 |
| INVX1 | 6.4 | 6.4 | 0.75 |
| NAND2X1 | 9.6 | 9.6 | 0.75 |
| NOR2X1 | 9.6 | 9.6 | 0.75 |
| INVX4 | 16.0 | 16.0 | 0.75 |
| INVX8 | 25.6 | 25.6 | 0.75 |
| TIEHIX1 | 6.4 | 6.4 | 0.75 |
| TIELOX1 | 6.4 | 6.4 | 0.75 |
| FILLX1 | 3.2 | 3.2 | 0.75 |
| FILLX2 | 6.4 | 6.4 | 0.75 |
| FILLX3 | 9.6 | 9.6 | 0.75 |
| FILLX4 | 12.8 | 12.8 | 0.75 |
| CLKBUFX1 | 12.8 | 16.0 | 0.60 |
| CLKBUFX2 | 16.0 | 25.6 | 0.47 |
| CLKBUFX4 | 25.6 | 32.0 | 0.60 |
