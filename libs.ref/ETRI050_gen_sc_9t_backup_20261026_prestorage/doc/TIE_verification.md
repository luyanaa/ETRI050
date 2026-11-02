# TIEHIX1 / TIELOX1 9T verification

Cells: TIEHIX1 and TIELOX1, 6.4 x 27 um = 172.8 um2 each.
Row: 27 um, site 3.2 um, M1 pins.

## Construction

- TIEHIX1: INVX1 with A tied to VSS; Y is constant 1.
- TIELOX1: INVX1 with A tied to VDD; Y is constant 0.
- Flat composite: label-free INVX1 core is flattened, top-level Y/VDD/VSS labels
  are added, and the CDL is expanded to a flat transistor netlist.

## Checks

| Check | TIEHIX1 | TIELOX1 |
|---|---|---|
| DRC | 0 | 0 |
| ANT | 0 | 0 |
| KLayout LVS | PASSED | PASSED |
| Netgen | MATCH | MATCH |
| Extracted function | 5.0 V | 0.0 V |
| Row matrix (13 cells) | 0 | 0 |

## LEF

- Y at 4.0..5.8, VDD/VSS rails.
- A is internal and tied to the rail.
- No 0/0 boundary.

## Limits

- Magic LVS/PEX, Liberty/corners, and detailed routing were not run.
- Cell names match the vendor 12T names; use _9T suffixes in mixed flows.
