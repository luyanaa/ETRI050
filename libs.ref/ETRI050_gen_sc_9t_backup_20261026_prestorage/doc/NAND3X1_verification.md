# NAND3X1 9T verification

Cell: NAND3X1, 16.0 x 27 um = 432.0 um2 (12T: 460.8 um2, -6%).
Row: 27 um, site 3.2 um, M1 pins.

## Topology

- NMOS W=6 series: VSS-C-net011-B-net08-A-Y. net011/net08 are diffusion-only.
- PMOS W=6 parallel: A/B/C from VDD to Y.
- Pins C/B/A left-to-right to match the CDL series order; Y on the right.

## DRC / LVS / function

| Check | Result |
|---|---|
| Single cell | 0 |
| All 10-cell two-cell pairs, R0/MY/MX | 0 |
| ANT | 0 |
| KLayout LVS | PASSED |
| Netgen against CDL | MATCH |
| Extracted four-pattern function | PASS |

Sensitized timing (5 V, 25 C, extracted netlist, CLOAD 24.17 fF):

| Arc | tphl (ns) | tplh (ns) |
|---|---:|---:|
| A, B=1, C=1 | 0.179 | 0.190 |
| B, A=1, C=1 | 0.202 | 0.225 |
| C, A=1, B=1 | 0.213 | 0.253 |

These are single-PVT diagnostic values, not Liberty.

## LEF

- C at 0.6..2.6, B at 3.8..5.8, A at 7.0..9.0, Y at 10.4..12.2.
- VDD: left/middle straps + rail. VSS: left strap + rail.
- Every CONT has a VIA1 spacing keepout; net011/net08 have no M1.
- No 0/0 boundary.

## Limits

- 16 um width is a routing-relaxed first pass; 12.8 um is a later optimization.
- Magic LVS/PEX, Liberty/corners, and detailed routing were not run.
- The cell name matches the vendor 12T NAND3X1; a mixed 12T/9T flow needs a
  _9T suffix or namespace.
