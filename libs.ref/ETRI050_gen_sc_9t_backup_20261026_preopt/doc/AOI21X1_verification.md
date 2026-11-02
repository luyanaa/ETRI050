# AOI21X1 9T verification

Cell: AOI21X1, 16.0 x 27 um = 432.0 um2 (12T: 460.8 um2, -6%).
Row: 27 um, site 3.2 um, M1 pins.

## Topology

- NMOS W=6 series (A/B) plus W=3 parallel C.
- PMOS W=9 parallel (A/B) plus W=9 series C.
- C devices are separate active islands (3 um NMOS, 9 um PMOS) so the C
  parallel/series connections do not share the A/B diffusion.
- The left gate is B and the right gate is A: reading from VSS gives
  VSS-B-net18-A-Y, which is the CDL Y-A-net18-B-VSS order. This avoids relying
  on the vendor gate-recognition normalization that the raw 12T AOI21 needs.
- net18 is diffusion-only. net17 is routed in M1 below the PMOS active.

## DRC

KLayout deck: libs.tech/klayout/etri_05um_converted_final.drc.

| Check | Result |
|---|---|
| Single cell | 0 |
| All 8-cell two-cell pairs, R0/MY/MX | 0 |
| Mixed 9T/18T frame | 0 |

## LVS and function

- KLayout LVS: PASSED.
- Netgen against the generated CDL: MATCH (zero W/L tolerance).
- Extracted four-pattern truth table: PASS.
- Sensitized timing (5 V, 25 C, extracted netlist, CLOAD 24.17 fF):

| Arc | tphl (ns) | tplh (ns) |
|---|---:|---:|
| A, B=1, C=0 | 0.167 | 0.226 |
| B, A=1, C=0 | 0.171 | 0.273 |
| C, A=0, B=0 | 0.152 | 0.139 |

These are single-PVT diagnostic values, not Liberty.

## LEF

- A at 3.8..5.8, B at 0.6..2.6, C at 7.0..9.1, Y at 13.0..14.8.
- VDD: rail + left/right straps; VSS: rail + left/right straps.
- Every CONT has a VIA1 spacing keepout; net17 is a pin-net route, not an OBS.
- No 0/0 boundary.

## Limits

- 16 um width is a routing-relaxed first pass; 12.8 um is a later optimization.
- Magic LVS/PEX, Liberty/corners, and detailed routing were not run.
- The cell name matches the vendor 12T AOI21X1; a mixed 12T/9T flow needs a
  _9T suffix or namespace.
