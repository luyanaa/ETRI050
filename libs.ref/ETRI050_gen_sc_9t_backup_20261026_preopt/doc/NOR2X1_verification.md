# NOR2X1 9T verification

Cell: NOR2X1, 9.6 x 27 um = 259.2 um2 (12T: 345.6 um2, -25%).
Row: 27 um, site 3.2 um, M1 pins.

## Topology

- PMOS W=9 series: VDD-A-net05-B-Y. The series middle net05 is
  diffusion-only.
- NMOS W=3 parallel: Y to VSS.
- Pins: A left, Y middle, B right. The middle Y pin keeps the Y route out of
  the A/B pin columns.

## DRC / LVS / function

| Check | Result |
|---|---|
| Single cell | 0 |
| All 9-cell two-cell pairs, R0/MY/MX | 0 |
| ANT | 0 |
| KLayout LVS | PASSED |
| Netgen against CDL | MATCH |
| Extracted four-pattern function | PASS |

Sensitized timing (5 V, 25 C, extracted netlist, CLOAD 24.17 fF):

| Arc | tphl (ns) | tplh (ns) |
|---|---:|---:|
| A, B=0 | 0.172 | 0.167 |
| B, A=0 | 0.136 | 0.144 |

These are single-PVT diagnostic values, not Liberty.

## LEF

- A at 0.6..2.6, Y at 3.8..5.8, B at 7.0..9.0.
- VDD: left strap + rail. VSS: left/right straps + rail.
- Every CONT has a VIA1 spacing keepout; net05 has no M1.
- No 0/0 boundary.

## Limits

- Magic LVS/PEX, Liberty/corners, and detailed routing were not run.
- The cell name matches the vendor 12T NOR2X1; a mixed 12T/9T flow needs a
  _9T suffix or namespace.
