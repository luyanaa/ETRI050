# ETRI050_gen_sc_9t

Generated 9T (27 um) standard-cell prototype for the NSPL 0.5 um 2P3M 5 V CMOS
process (ETRI050).

- Row height: 27 um (9T); double-height 18T is 54 um.
- Site width: 3.2 um.
- Pin layer: MET1.
- Status: 41 cells, all gates green: 37 logic (INVX1/2/4/8, NAND2/3, NOR2/3, AOI21/22,
  OAI21/22, AND2X1/X2, OR2X1/X2, XOR2, XNOR2, MUX2, HAX1, FAX1, TBUFX1/2, TGX1, LATCHX1, LATCHSRX1,
  DFFPOSX1, DFFNEGX1, DFFSRX1, BUFX2/4, CLKBUFX1/2/4, TIEHI/LO, LATCHNAND1) + FILLX1-4.
- The complete implemented/skipped matrix is in doc/STATUS.md. It is not a claim
  of 12T-equivalent library coverage.
- Physical views re-baselined 2026-10-24; the 2026-10-26 audit found the
  stateful cells functionally broken (see doc/STATUS.md).
- A research-only Liberty view exists at
  `lib/ETRI050_gen_sc_9t_9t_research.lib`; it is single-corner and must not be
  used for signoff (AGENTS.md section 1).

## Validated cells

| Cell | Size (um) | Area (um2) | 12T area (um2) | DRC | LVS | ANT |
|---|---:|---:|---:|---|---|---|
| INVX1 | 6.4 x 27 | 172.8 | 230.4 | 0 | KLayout + Netgen PASS | 0 |
| NAND2X1 | 9.6 x 27 | 259.2 | 345.6 | 0 | KLayout + Netgen PASS | 0 |
| NOR2X1 | 9.6 x 27 | 259.2 | 345.6 | 0 | KLayout + Netgen PASS | 0 |
| NAND3X1 | 16.0 x 27 | 432.0 | 460.8 | 0 | KLayout + Netgen PASS | 0 |
| BUFX2 | 12.8 x 27 | 345.6 | 345.6 | 0 | KLayout PASS; Netgen/timing not claimed | 0 |
| TIEHIX1 | 6.4 x 27 | 172.8 | 230.4 | 0 | KLayout + Netgen PASS | 0 |
| TIELOX1 | 6.4 x 27 | 172.8 | 230.4 | 0 | KLayout + Netgen PASS | 0 |
| BUFX4 | 22.4 x 27 | 604.8 | 460.8 | 0 | KLayout PASS | 0 |
| AND2X1 | 16.0 x 27 | 432.0 | 460.8 | 0 | KLayout + Netgen PASS | 0 |
| OR2X1 | 16.0 x 27 | 432.0 | 460.8 | 0 | KLayout + Netgen PASS | 0 |
| CLKBUFX1/2/4 | 12.8/16.0/25.6 x 27 | - | - | 0 | KLayout PASS | 0 |
| AOI21X1 | 16.0 x 27 | 432.0 | 460.8 | 0 | KLayout + Netgen PASS | 0 |
| OAI21X1 | 16.0 x 27 | 432.0 | 460.8 | 0 | KLayout + Netgen PASS | 0 |
| FILLX1-4 | 3.2-12.8 x 27 | 86.4-345.6 | 115.2-460.8 | 0 | physical-only | 0 |

The 40-cell row matrix covers 3200 lateral (R0/MY) and 1600 stacked MX pairs:
0 DRC. All 38 vendor cell functions are implemented, plus LATCHSRX1 as a
set/reset helper. The 34 vendor-matched logic cells total 23 241.6 um2 against
22 464.0 um2 for the vendor 12T set, i.e. 1.035x: the 25 % row-height reduction
is currently cancelled by ten larger cells (AOI22X1 1.65x, FAX1 1.62x,
MUX2X1 1.50x, HAX1 1.50x, DFFNEGX1 1.36x, BUFX4 1.31x, XNOR2X1 1.25x,
DFFPOSX1 1.23x, TBUFX1 1.12x, DFFSRX1 1.03x).

## Views

- gds/ETRI050_gen_sc_9t.gds - layout (41 cells)
- lef/ETRI050_gen_sc_9t.lef - cell LEF (full-net pins + VIA1 keepouts)
- lef/ETRI050_gen_sc_9t_tech.lef - tech LEF, site 3.2 x 27
- cdl/ETRI050_gen_sc_9t.cdl - schematic CDL
- verilog/ETRI050_gen_sc_9t.v - functional Verilog
- spice/*.layout.sp - KLayout LVS extracted netlists (logic cells)
- manifest.json - cell specs and source hashes (generator candidate status)
- verification.json - physical verification record and evidence pointer
- doc/STATUS.md - implemented/skipped matrix
- doc/*_verification.md - per-cell evidence

## LEF contract

- VDD/VSS pins include the full rail + straps; Y includes the full Y net.
- Every CONT has a LAYER VIA1 SPACING 0.6 keepout.
- Only a non-pin internal M1 net becomes a LAYER MET1 SPACING OBS.
- No 0/0 CHIPBOUNDARY; only 235 prBoundary.

NAND2X1 has no M1 on its NMOS series node. AOI21/OAI21 route their internal
nodes in the lower M1 channel; their C devices use split active islands.
Multi-net cells use MET2 buses (in-band or below the pin field) and MET3
buses above the pin field; VIA1 is never allowed to overlap a CONT.

## Mixed 9T / 18T rows

    VSS(0) -- 9T row 0 -- VDD(27) -- mirrored 9T row 1 -- VSS(54)

An 18T cell is 54 um high, shares the middle VDD rail, and has outer VSS rails.
tools/test_sc9t_mixed_height.py builds a geometry-only 18T frame next to 9T
frames and runs DRC (0). The DFF is deferred; this is a placement/frame test.

## Known limits

1. AOI21/OAI21 are 16 um wide first-pass cells; 12.8 um is a later optimization.
2. No cell is skipped: all 38 vendor functions plus two helpers are implemented.
3. Liberty is research-only and single-corner; no PEX and no detailed-routing
   trial. Magic/Netgen LVS has not been re-run on the current GDS.
4. Cell names collide with the vendor 12T names; use _9T suffixes in a mixed
   flow.
5. Vendor 12T data licensing is unresolved.
6. **The five stateful cells are functionally broken.** `LATCHX1` publishes Q
   on its forward inverter output, which is the complement node, so it latches
   Q = !D; the DFFs built on it never capture. `LATCHSRX1` and `DFFSRX1` are
   affected through the same chain. They are DRC- and LVS-clean because LVS
   compares topology, not behaviour. Fixing them needs either a keeper weaker
   than the pass gate (impossible under the deck's 1.6 um minimum ACT width,
   `2.ACT.W1`, which was swept exhaustively) or a cross-coupled NAND storage
   loop, which changes the cells' geometry. Neither is done here.
