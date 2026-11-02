# ETRI050_gen_sc_9t

Generated 9T (27 um) standard-cell prototype for the NSPL 0.5 um 2P3M 5 V
ETRI050 process. This is an experimental library, not a released or signoff
library.

- Row height: 27 um (9T); site width: 3.2 um.
- Installed inventory: 37 logic cells (34 vendor-matched cells: 30 combinational
  and 4 storage, plus TGX1, LATCHSRX1 and LATCHNAND1 helpers) and FILLX1-4.
- The original full library is backed up at
  `libs.ref/ETRI050_gen_sc_9t_backup_20261026_preopt`; it was byte-compared to
  the original before optimization and left unchanged.
- Current source-of-truth status and evidence limits are in `doc/STATUS.md`.
  The final full-suite record is `verification.json`, backed by
  `audit/sc9t_opt_20261026/verification_r4/`. Historical pre-optimization
  totals are not the final result.

## Measured area budgets

The 34 common-logic budget comprises 30 combinational cells and four storage
cells. Areas below compare the installed pre-optimization geometry, the
optimized geometry, and the vendor 12T footprints:

| Group | Cells | Pre-optimization 9T (um2) | Optimized 9T (um2) | Vendor 12T (um2) |
|---|---:|---:|---:|---:|
| Common logic | 34 | 26,006.4 | 24,019.2 | 22,464.0 |
| Combinational | 30 | 17,020.8 | 15,638.4 | 17,049.6 |
| Storage | 4 | 8,985.6 | 8,380.8 | 5,414.4 |

The 9T common-logic total is 1,987.2 um2 smaller than the pre-optimization
version, but remains larger than the vendor 12T total. This is a measured local
optimization, not a global area optimum or a block-level density/PPA claim.

## Optimized widths

These are all eleven changed cell widths; cell height remains 27 um.

| Cell | Before (um) | Optimized (um) |
|---|---:|---:|
| AOI22X1 | 35.2 | 19.2 |
| XNOR2X1 | 32.0 | 25.6 |
| HAX1 | 44.8 | 38.4 |
| FAX1 | 89.6 | 83.2 |
| TBUFX1 | 19.2 | 16.0 |
| TBUFX2 | 19.2 | 16.0 |
| MUX2X1 | 32.0 | 22.4 |
| LATCHNAND1 | 38.4 | 35.2 |
| DFFSRX1 | 102.4 | 99.2 |
| DFFPOSX1 | 83.2 | 76.8 |
| DFFNEGX1 | 89.6 | 76.8 |

`LATCHX1` and `LATCHSRX1` remain 57.6 um wide. The compact mirrored
cross-coupled NAND latch is reduced to 35.2 um; the three DFFs also have
reduced widths. `AOI22X1` uses a native AOI22 transistor network rather than a
larger generic gate decomposition. The XNOR/half-adder/full-adder parity path
shares the `A xor B` term instead of duplicating its generation; the full-adder
carry is selected from that shared term:

```text
P  = A xor B
SUM = P xor C
CO  = A * ~P + C * P
```

`TGX1` and `MUX2X1` use real NMOS/PMOS transmission-gate pass switches. The
corrected extracted-function checks cover both outputs over the complete input
truth tables of HAX1 and FAX1. The older FAX1 check observed SUM only and
missed its carry-output defect; the carry is now the expression above.

The failed latch experiment was limited to the former always-on,
minimum-width-keeper topology: the process minimum keeper width prevented that
particular feedback ratio from writing. It does not show that transmission-gate
latches are physically impossible. The installed LATCHX1/LATCHSRX1 use NAND
storage loops.

## Physical, functional and routing evidence

The final gate passed 41/41 single-cell DRC/ANT and 37/37 logic-cell
KLayout LVS/extracted-function checks. The complete row matrix contains
3362 lateral pairs (real MY), 1681 stacked pairs and 328 narrow-filled-gap
cases; DRC and ANT each have zero items. Both HA/FA outputs and storage
capture/hold/asynchronous controls are exercised, not inferred from LVS.
The current GDS SHA-256 is
`76a76f412ef92982819bd402edfb9f634b1e99ace4b997dbfa00757e71cab1b3`.

A controlled signal-only pin-access routing comparison is archived under
`audit/sc9t_opt_20261026/routing_r2_baseline/` and
`audit/sc9t_opt_20261026/routing_r4_optimized/`. Both runs used 74 logic
instances, the same 512 x 270 um core, placement/tracks/settings, and the
pre-fill logical connectivity graph
`4951c5154b7610ccd9182f4decd7ffbd3477ed1f125804a802416dfbe394d654`.
All signal nets have loads; native fillers are then inserted to tile the rows.

| Measure | Original backup | Optimized |
|---|---:|---:|
| Cell instance area (um2) | 57,888.0 | 53,740.8 |
| Utilization | 41.875% | 38.875% |
| Physical filler instances | 256 | 268 |
| Global-route vias | 347 | 282 |
| Estimated route wirelength (um) | 8,677.75 | 8,704.78 |
| Placement displacement, mean / max (um) | 13.776 / 40.962 | 15.447 / 51.007 |
| Detailed-route result | Failed; 40 DRT-0073 pin-access errors, no routed DB | Passed; 0 placement violations, global overflow and detailed-route violations |
| Streamed native-GDS DRC / ANT | Not reached | 0 / 0 |
| Detailed-route wirelength (um) / vias | Not available | 11,070 / 332 |

The routed optimized instance area is 4,147.2 um2 lower (about 7.2%), with
3.0 percentage points less utilization and 65 fewer global-route vias. The
estimated route wirelength is about 27 um (0.31%) higher, placement
displacement increased. Catalogue GDS metal totals (one instance of each of
the 41 cells) shifted by layer: MET1 14,581.815 -> 13,872.955 um2, MET2
3,165.8 -> 3,275.13 um2, MET3 2,572.2 -> 2,074.8 um2; VIA1 cuts 174 -> 197
and VIA2 cuts 145 -> 117. The original did
not produce a detailed-route database, so the successful optimized detailed
route has no detailed-route baseline comparison. This measures geometry and
pin-access routing, not timing, powered routing, or full-chip PPA.

The successful streamout contains all 74 native logic macros and 268 native
fillers, each geometry-XOR checked against the candidate GDS, plus the routed
wires. Its canonical whole-layout DRC and antenna reports both have zero
items. Earlier unfilled/partial-mask attempts are archived failed experiments,
not the final result. Logic area and utilization above exclude fillers.

## LEF contract

- LEF pin shapes publish the fully connected, electrically real MET1/MET2/MET3
  conductors for each terminal rather than only a partial M1 access shape or
  disconnected intent geometry. Router access was exercised in the controlled
  comparison above.
- VDD/VSS pins include their full rails and straps; Y includes the full Y net.
- Every CONT has a VIA1 spacing keepout; only non-pin internal M1 becomes a
  MET1 OBS. There is no 0/0 CHIPBOUNDARY; cells carry the prBoundary.

The router-facing pin publication is a geometry/access result, not a substitute
for final full-library qualification.

## Views

- `gds/ETRI050_gen_sc_9t.gds` - layout
- `lef/ETRI050_gen_sc_9t.lef` - cell LEF
- `lef/ETRI050_gen_sc_9t_tech.lef` - tech LEF, site 3.2 x 27
- `cdl/ETRI050_gen_sc_9t.cdl` - schematic CDL
- `verilog/ETRI050_gen_sc_9t.v` - functional Verilog
- `lib/ETRI050_gen_sc_9t_9t_research.lib` - research-only Liberty
- `manifest.json` - cell specs and source hashes
- `verification.json` - observed final full-suite physical/function record
- `spice/*.layout.sp` - 37 current KLayout-extracted logic circuits; old
  named/Magic extracts are retained only in the original-library backup
- `doc/STATUS.md` - current status, open qualification items and historical records

Older per-cell reports and planning records in `doc/` are retained as historical
evidence; only the current status, ledger and linked final runs qualify this GDS.

## Open qualification

- Fresh research-only characterization produced 35 cells and 268 timing
  tables; the actual OpenROAD reader accepted all 35. It is a partial
  intrinsic pin-to-pin view, not formal timing, complete sequential mapping,
  setup/hold, SS/FF corners, extracted timing or signoff evidence.
- Formal Liberty/characterization, Magic/Netgen checks on optimized GDS, a real
  18T cell, powered and timed 12T-vs-9T block PPA, and vendor signoff remain
  open.
- The installed cell names collide with vendor 12T names; use a namespace or
  `_9T` suffix in a mixed flow.
- Vendor 12T data licensing remains unresolved.
