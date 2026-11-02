# ETRI050 9T cell area catalogue

This page compares the optimized 9T cell catalogue with the original backup
manifest and same-named vendor 12T LEF macros. The installed 9T manifest gives
the current widths and 27 um height; the vendor LEF gives 12T widths and 36 um
height. Areas are footprint arithmetic, `width x height`, not transistor area.

The comparison is catalogue-level and unweighted: it does not model instance
usage, equal drive strength, fanout, timing, placement, routing or block PPA.
The optimized candidate geometry is not itself a physical-verification result;
see `STATUS.md` for current qualification status.

## Full same-named catalogue

The table contains the 34 vendor-matched logic cells (30 combinational and 4
storage) plus four physical-only fillers. The 9T backup column is from
`libs.ref/ETRI050_gen_sc_9t_backup_20261026_preopt/manifest.json`; optimized
widths are from the installed manifest; 12T dimensions are from
`ETRI050_fd_sc_12t.lef`. The area ratio is optimized 9T area divided by vendor
12T area.

| Cell | Class | Backup width (um) | Optimized width (um) | Optimized area (um2) | 12T width (um) | 12T area (um2) | Area ratio |
|---|---|---:|---:|---:|---:|---:|---:|
| AND2X1 | comb. | 16.0 | 16.0 | 432.0 | 12.8 | 460.8 | 0.938 |
| AND2X2 | comb. | 19.2 | 19.2 | 518.4 | 16.0 | 576.0 | 0.900 |
| AOI21X1 | comb. | 16.0 | 16.0 | 432.0 | 12.8 | 460.8 | 0.938 |
| AOI22X1 | comb. | 35.2 | 19.2 | 518.4 | 16.0 | 576.0 | 0.900 |
| BUFX2 | comb. | 12.8 | 12.8 | 345.6 | 9.6 | 345.6 | 1.000 |
| BUFX4 | comb. | 22.4 | 22.4 | 604.8 | 12.8 | 460.8 | 1.312 |
| CLKBUFX1 | comb. | 12.8 | 12.8 | 345.6 | 16.0 | 576.0 | 0.600 |
| CLKBUFX2 | comb. | 16.0 | 16.0 | 432.0 | 25.6 | 921.6 | 0.469 |
| CLKBUFX4 | comb. | 25.6 | 25.6 | 691.2 | 32.0 | 1,152.0 | 0.600 |
| DFFNEGX1 | storage | 89.6 | 76.8 | 2,073.6 | 35.2 | 1,267.2 | 1.636 |
| DFFPOSX1 | storage | 83.2 | 76.8 | 2,073.6 | 35.2 | 1,267.2 | 1.636 |
| DFFSRX1 | storage | 102.4 | 99.2 | 2,678.4 | 60.8 | 2,188.8 | 1.224 |
| FAX1 | comb. | 89.6 | 83.2 | 2,246.4 | 41.6 | 1,497.6 | 1.500 |
| FILLX1 | fill | 3.2 | 3.2 | 86.4 | 3.2 | 115.2 | 0.750 |
| FILLX2 | fill | 6.4 | 6.4 | 172.8 | 6.4 | 230.4 | 0.750 |
| FILLX3 | fill | 9.6 | 9.6 | 259.2 | 9.6 | 345.6 | 0.750 |
| FILLX4 | fill | 12.8 | 12.8 | 345.6 | 12.8 | 460.8 | 0.750 |
| HAX1 | comb. | 44.8 | 38.4 | 1,036.8 | 22.4 | 806.4 | 1.286 |
| INVX1 | comb. | 6.4 | 6.4 | 172.8 | 6.4 | 230.4 | 0.750 |
| INVX2 | comb. | 9.6 | 9.6 | 259.2 | 9.6 | 345.6 | 0.750 |
| INVX4 | comb. | 16.0 | 16.0 | 432.0 | 16.0 | 576.0 | 0.750 |
| INVX8 | comb. | 25.6 | 25.6 | 691.2 | 25.6 | 921.6 | 0.750 |
| LATCHX1 | storage | 57.6 | 57.6 | 1,555.2 | 19.2 | 691.2 | 2.250 |
| MUX2X1 | comb. | 32.0 | 22.4 | 604.8 | 16.0 | 576.0 | 1.050 |
| NAND2X1 | comb. | 9.6 | 9.6 | 259.2 | 9.6 | 345.6 | 0.750 |
| NAND3X1 | comb. | 16.0 | 16.0 | 432.0 | 12.8 | 460.8 | 0.938 |
| NOR2X1 | comb. | 9.6 | 9.6 | 259.2 | 9.6 | 345.6 | 0.750 |
| NOR3X1 | comb. | 16.0 | 16.0 | 432.0 | 12.8 | 460.8 | 0.938 |
| OAI21X1 | comb. | 16.0 | 16.0 | 432.0 | 12.8 | 460.8 | 0.938 |
| OAI22X1 | comb. | 19.2 | 19.2 | 518.4 | 16.0 | 576.0 | 0.900 |
| OR2X1 | comb. | 16.0 | 16.0 | 432.0 | 12.8 | 460.8 | 0.938 |
| OR2X2 | comb. | 19.2 | 19.2 | 518.4 | 16.0 | 576.0 | 0.900 |
| TBUFX1 | comb. | 19.2 | 16.0 | 432.0 | 12.8 | 460.8 | 0.938 |
| TBUFX2 | comb. | 19.2 | 16.0 | 432.0 | 16.0 | 576.0 | 0.750 |
| TIEHIX1 | comb. | 6.4 | 6.4 | 172.8 | 6.4 | 230.4 | 0.750 |
| TIELOX1 | comb. | 6.4 | 6.4 | 172.8 | 6.4 | 230.4 | 0.750 |
| XNOR2X1 | comb. | 32.0 | 25.6 | 691.2 | 19.2 | 691.2 | 1.000 |
| XOR2X1 | comb. | 25.6 | 25.6 | 691.2 | 19.2 | 691.2 | 1.000 |

## 34-cell common-logic area budget

The aggregate ratio is the ratio of summed areas, not an unweighted average of
the per-cell ratios above. Fillers are not included.

| Group | Count | Backup 9T area (um2) | Optimized 9T area (um2) | Vendor 12T area (um2) | Optimized / 12T |
|---|---:|---:|---:|---:|---:|
| Common logic | 34 | 26,006.4 | 24,019.2 | 22,464.0 | 1.069 |
| Combinational | 30 | 17,020.8 | 15,638.4 | 17,049.6 | 0.917 |
| Storage | 4 | 8,985.6 | 8,380.8 | 5,414.4 | 1.548 |

The optimized 34-cell total is 1,987.2 um2 smaller than the backup geometry,
but 1,555.2 um2 larger than the vendor 12T total. This is a cell-catalogue
comparison, not an equal-drive or usage-weighted comparison.

## Three non-matched helpers

These helpers have no same-named vendor 12T macro in the comparison LEF and are
not included in the 34-cell budget or 38-cell matched table.

| Helper | Optimized width (um) | Optimized area (um2) |
|---|---:|---:|
| TGX1 | 12.8 | 345.6 |
| LATCHSRX1 | 57.6 | 1,555.2 |
| LATCHNAND1 | 35.2 | 950.4 |

## Interpretation and limits

The ratio is purely `optimized 9T width x 27 / vendor 12T width x 36`. Equal
cell names do not guarantee equal drive, pin capacitance, delay or load
capability. No instance mix, placement density, routing, timing, power or
block-level 12T-vs-9T PPA is inferred, and no global area optimum is claimed.

## Historical optimization notes (superseded)

The round-by-round measurements below describe older prototypes. They are
retained as design history only; the matched-cell table and budget above are
current. In particular, the earlier TG-based `LATCHX1` at 25.6 um and
`DFFPOSX1`/`DFFNEGX1` at 57.6 um were functionally broken and are not the
current widths. The working storage cells use NAND-loop latches; current
`LATCHX1` is 57.6 um and the DFF widths are shown in the current table.

### Earlier sizing rounds

| Round | Historical change | Supersession note |
|---|---|---|
| 1 | NOR3X1 32.0 -> 16.0; LATCHX1 38.4 -> 25.6; DFFPOSX1/DFFNEGX1 83.2 -> 57.6; DFFSRX1 96.0 -> 83.2 | The TG-based latch/DFF widths failed functionally; current storage uses the larger NAND-loop implementation. |
| 2 | INVX2 12.8 -> 9.6; INVX4 25.6 -> 16.0; INVX8 51.2 -> 25.6; AND2X2/OR2X2 22.4 -> 19.2 | Older multi-finger and compound-cell sizing record; use current widths above. |
| 3 | TBUFX2 38.4 -> 19.2 | Later reduced to 16.0 um. |
| 4 | MUX2X1 35.2 -> 22.4 | Early pass-gate floorplan had an S/SB gate-split defect; current 22.4 um geometry is the corrected implementation. |
| 5 | CLKBUFX4 51.2 -> 25.6; CLKBUFX2 25.6 -> 16.0; BUFX4 25.6 -> 22.4 | Widths match the current table. |

The early TG latch and DFF designs, the first MUX2X1 gate layout, and their
contemporaneous verification claims do not describe current functional or
physical qualification.
