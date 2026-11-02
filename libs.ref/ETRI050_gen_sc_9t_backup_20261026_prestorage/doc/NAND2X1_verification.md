# NAND2X1 9T verification

Cell: NAND2X1, 9.6 x 27 um = 259.2 um2 (12T: 345.6 um2, -25%).
Row: 27 um, site 3.2 um, M1 pins.

## Topology

- NMOS W=6, series: Y - A - net08 - B - VSS.
- PMOS W=6, parallel: Y - A/B - VDD.
- Gates at x=3.25..3.75 (A) and 5.85..6.35 (B); W/L is identical to the vendor
  12T NAND2 CDL (6/0.5).

The NMOS series middle node (net08) is a diffusion-only island: it has no
CONT and no M1. The Y net runs from the NMOS left drain through the gap
between the two gates to the PMOS middle (Y) region. A simple rectangular Y
strap across the NMOS active would contact net08 and short the series stack.

The A/B gate contacts are at y=10.5..11.1; the A/B pin bottom is 9.9, giving
the CONT 0.6 um MET1 enclosure (7.CONT.E3) while the POLY tab keeps 0.5 um
POLY enclosure (7.CONT.E2).

## DRC

KLayout deck: libs.tech/klayout/etri_05um_converted_final.drc.

| Check | Result |
|---|---|
| Single cell | 0 violations |
| INVX1/NAND2X1 all two-cell pairs, R0 | 0 |
| INVX1/NAND2X1 all two-cell pairs, MY | 0 |
| INVX1/NAND2X1 all two-cell pairs, MX | 0 |
| Mixed 9T/18T frame | 0 |

The row matrix contains 8 lateral pairs (INV/INV, INV/NAND, NAND/INV,
NAND/NAND, each R0 and MY) and 4 stacked pairs.

## LVS

KLayout deck: libs.tech/klayout/etri_05um.lvs. Result: LVS PASSED.
Netgen comparison of the KLayout-extracted netlist against the CDL:
MATCH (zero W/L tolerance).

Extracted devices:

    MM1 6 A Y VSS nmos4 W=6 L=0.5   # series top
    MM2 VSS B 6 VSS nmos4 W=6 L=0.5 # series bottom
    MM3 Y A VDD VDD pmos4 W=6 L=0.5
    MM4 VDD B Y VDD pmos4 W=6 L=0.5

The internal node is 6 (net08). KLayout/Netgen agree that it is not Y.

## Functional and timing smoke

Extracted-transistor ngspice, 5 V, 25 C, CLOAD 24.17 fF, 0.2 ns input
transition, four input patterns:

| A | B | Y expected | Y observed |
|---|---|---|---|
| 0 | 0 | 1 | 5.0 V |
| 0 | 1 | 1 | 5.0 V |
| 1 | 0 | 1 | 5.0 V |
| 1 | 1 | 0 | 0.0 V |

Sensitized arcs (diagnostic, not Liberty):

| Arc | tphl (ns) | tplh (ns) |
|---|---:|---:|
| A, B=1 | 0.100 | 0.136 |
| B, A=1 | 0.101 | 0.167 |

These are single-PVT values on the extracted netlist, not PEX and not a
characterized Liberty table.

## LEF

- A pin: RECT 0.6 9.9 2.6 13.7
- B pin: RECT 7 9.9 9 13.7
- Y pin: four rects covering the full Y net (NMOS left, inter-gate strap,
  middle pad, PMOS middle).
- VDD: rail + two straps (1 18 2.8 26, 6.8 18 8.6 26).
- VSS: rail + right strap (6.8 1 8.6 6.1).
- 21 CONT/VIA1 spacing keepouts.
- No blanket M1 OBS and no internal M1 net; net08 has no M1.
- No 0/0 boundary.

## Evidence

- audit/sc9t_2026-10-24/NAND2X1_drc.lyrdb
- audit/sc9t_2026-10-24/NAND2X1_ant.lyrdb
- audit/sc9t_2026-10-24/NAND2X1_lvs.lvsdb
- audit/sc9t_2026-10-24/NAND2X1.layout.sp
- audit/sc9t_2026-10-24/netgen_nand2/
- audit/sc9t_2026-10-24/nand2_functional_timing.json
- audit/sc9t_2026-10-24/ROW2_drc.lyrdb

## Limits

- Magic LVS/PEX was not run for this cell.
- No Liberty/corners, no detailed-routing/pin-access trial.
- The timing numbers are single-PVT extracted-netlist values.
- The cell name matches the vendor 12T NAND2X1; a mixed 12T/9T flow needs a
  _9T suffix or namespace.
