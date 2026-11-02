# OAI21X1 9T verification

Cell: OAI21X1, 16.0 x 27 um = 432.0 um2 (12T: 460.8 um2, -6%).
Row: 27 um, site 3.2 um, M1 pins.

## Topology

- NMOS W=6 parallel (A/B) plus W=6 series C.
- PMOS W=9 series (A/B) plus W=6 parallel C.
- Split C islands: the NMOS C series source is the A/B parallel net011; the
  PMOS C parallel source is VDD. net010 (PMOS A/B series middle) is
  diffusion-only.
- Left gate is B and right gate is A, so the PMOS series reads
  VDD-B-net010-A-Y, matching the CDL. The NMOS A/B parallel pair is
  order-insensitive.
- net011 is routed in M1 below the pins; Y is routed above it to the Y pin.

## DRC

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
| A, B=0, C=1 | 0.149 | 0.258 |
| B, A=0, C=1 | 0.180 | 0.286 |
| C, A=1, B=0 | 0.122 | 0.160 |

These are single-PVT diagnostic values, not Liberty.

## LEF

- A at 3.8..5.8, B at 0.6..2.6, C at 7.0..9.1, Y at 13.0..14.8.
- VDD: A/B left strap + C left strap + rail; VSS: A/B left/right straps + rail.
- Every CONT has a VIA1 spacing keepout; net011 is a pin-net route.
- No 0/0 boundary.

## Limits

- 16 um width is a routing-relaxed first pass.
- Magic LVS/PEX, Liberty/corners, and detailed routing were not run.
- The cell name matches the vendor 12T OAI21X1; a mixed 12T/9T flow needs a
  _9T suffix or namespace.
