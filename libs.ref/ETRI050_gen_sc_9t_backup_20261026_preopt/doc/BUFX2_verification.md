# BUFX2 9T verification (hierarchical prototype)

Cell: BUFX2, 12.8 x 27 um = 345.6 um2 (12T: 345.6 um2).
Row: 27 um, site 3.2 um, M1 pins.

## Construction

Two label-free INVX1 cores are placed at x=0 and x=6.4. The first Y is routed
to the second A in the upper M1 channel (y=14.7..15.7). Top-level labels are
only A/Y/VDD/VSS; the child cores carry no text, which is required to keep the
LVS top pin set clean.

## Checks

| Check | Result |
|---|---|
| Single cell DRC | 0 |
| All 11-cell two-cell pairs, R0/MY/MX | 0 |
| ANT | 0 |
| KLayout LVS | PASSED |
| Extracted function | PASS |
| Netgen | NOT RUN: hierarchical comparison returned UNKNOWN |
| Timing | NOT CHARACTERIZED |

The 12T BUFX2 area is the same as BUFX2's 12.8 x 27; there is no area gain for
this hierarchical prototype.

## LEF

- A at 0.6..2.6, Y at 10.4..12.2, VDD/VSS rails over the full 12.8 width.
- OBS is computed recursively from the child cores.
- No 0/0 at the top cell.

## Limits

- Hierarchical composite; Netgen and timing are not claimed.
- A flat composite (or a real BUFX2 layout) is needed before production use.
