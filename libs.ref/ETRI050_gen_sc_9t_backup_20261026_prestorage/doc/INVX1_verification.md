# INVX1 9T verification

Cell: INVX1, 6.4 x 27 um = 172.8 um2 (12T: 230.4 um2, -25%).
Row: 27 um, site 3.2 um, M1 pins.

## Frame contract (2026-10-24)

The installed frame now follows the vendor 12T boundary convention:

- VSS rail: -1.0 .. 1.0 (centre 0)
- VDD rail: 26.0 .. 28.0 (centre 27)
- top N+ tap: 26.1 .. 27.9 (centre 27)
- NWELL top: 28.4 (row boundary + 1.4)
- prBoundary 235: 0 .. 6.4 x 0 .. 27
- no 0/0 CHIPBOUNDARY in a cell GDS

The previous installed GDS had the VDD rail/tap centred at 26 and NWELL top at
27.4. It passed a non-mirrored lateral pair but failed standard row placement:

| Row placement | Old installed GDS | Current GDS |
|---|---:|---:|
| R0 + R0 (non-mirrored lateral) | 0 | 0 |
| R0 + MY (left-right mirror) | 2 (5.NSD.S1, 6.PSD.S1) | 0 |
| R0 + MX (stacked/mirrored row) | 1 (2.ACT.S) | 0 |

A standard-cell row must survive MY and MX. A "2-cell row" that only tests
R0+R0 is not sufficient evidence.

## DRC

KLayout deck: libs.tech/klayout/etri_05um_converted_final.drc.

| Check | Result |
|---|---|
| Single cell | 0 violations |
| 2-cell R0 lateral | 0 violations |
| 2-cell MY lateral | 0 violations |
| 2-cell MX stacked | 0 violations |

## LVS

Canonical KLayout deck: libs.tech/klayout/etri_05um.lvs.
Result: LVS PASSED against cdl/ETRI050_gen_sc_9t.cdl.

Extracted netlist (spice/INVX1.layout.sp):

    .SUBCKT INVX1 1 2 3 4
    * net 1 Y
    * net 2 VSS
    * net 3 A
    * net 4 VDD
    M$1 1 3 2 2 nmos4 L=0.5U W=3U ...
    M$2 1 3 4 4 pmos4 L=0.5U W=6U ...
    .ENDS INVX1

The NMOS bulk is VSS and the PMOS bulk is VDD. The extracted device W/L is
3/0.5 and 6/0.5, matching the CDL.

## Antenna

KLayout antenna deck: libs.tech/klayout/etri_05um_ant.drc.
Result: 0 violations. The deck is conservative (diode protection is not
waived).

## LEF abstraction

The 9T LEF now follows the vendor 12T abstraction rather than treating every
non-pin M1 shape as an obstruction:

- VDD pin: VDD rail + VDD strap (RECT -0.9 26 7.3 28 and RECT 0.95 18 2.75 26).
- VSS pin: VSS rail + VSS strap (RECT -0.9 -1 7.3 1 and RECT 0.95 1 2.75 4.9).
- Y pin: the full Y strap (RECT 4 1.9 5.8 22.4), not a small middle pad.
- Every CONT has a LAYER VIA1 SPACING 0.6 keepout (15 cuts).
- There is no blanket M1 OBS. Only a future non-pin internal M1 net (for
  example a NAND2 series node) becomes LAYER MET1 SPACING 0.8 OBS.
- The cell has no 0/0 shape; only 235 prBoundary.

This matters because a router may otherwise drop a VIA1 on the gate CONT under
the A pin, and because blocking all internal M1 would throw away most of the
three-metal routing resource.

## Mixed 9T / 18T rows

tools/test_sc9t_mixed_height.py builds a geometry-only 18T frame
(6.4 x 54 um) and places it beside 9T frames in a two-row stack:

    VSS(0) -- 9T row 0 -- VDD(27) -- mirrored 9T row 1 -- VSS(54)

The 18T cell uses the shared middle VDD rail and two outer VSS rails. Result:
DRC 0 and a LEF SIZE 6.4 BY 54. This is a row/frame contract, not a DFF.
The DFF is intentionally deferred; a future double-height 18T DFF can use this
frame without forcing a single-height 9T DFF.

## Evidence

- audit/sc9t_2026-10-24/summary.json
- audit/sc9t_2026-10-24/drc_single.lyrdb
- audit/sc9t_2026-10-24/ant_single.lyrdb
- audit/sc9t_2026-10-24/lvs.lvsdb
- audit/sc9t_2026-10-24/ROW_lat.lyrdb, ROW_mir.lyrdb, ROW_mx.lyrdb
- audit/sc9t_2026-10-24/mixed/summary.json

## Known limits

- Magic/Netgen LVS was not rerun in this pass. The earlier Magic LVS result
  remains scoped to the old GDS; re-run it against the installed GDS before
  claiming dual-engine closure.
- No Liberty, no characterization, no corners.
- No detailed routing/pin-access run. The LEF now exposes the right pins and
  VIA1 keepouts, but a router trial is still required.
- The 18T frame has no devices; it is not a DFF.
- Vendor 12T data licensing remains unresolved; see the top-level README.
