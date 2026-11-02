# ETRI050_gen_sc_9t cell status

This is the native-storage experimental 9T library, not a signoff-released
or 12T-equivalent library. It contains 37 logic cells: 34 vendor-matched
names (30 combinational and four storage) plus TGX1, LATCHSRX1 and LATCHNAND1;
FILLX1-4 are physical-only. The canonical delivery is
`/grid/ETRI050/libs.ref/ETRI050_gen_sc_9t`, using `/grid/ETRI050/libs.tech`.
The final audit's installation receipt records the actual cutover.

Two immutable full-library backups remain beside the delivery:
`ETRI050_gen_sc_9t_backup_20261026_preopt` (43 files) and
`ETRI050_gen_sc_9t_backup_20261026_prestorage` (60 files). Their byte inventories
were checked before and after the completed qualification workflow. Both
match their complete original byte inventories. Neither backup is a current
model, extraction or characterization output directory.

## Current verification state

Final evidence root:
`/grid/ETRI050/audit/sc9t_storage_native_20261028`.
The current GDS SHA-256 is
`3d0ce3ec3840f47064b72b723ad8824e9403475ddeb821ee9493848dc5f52272`.
`freeze.json` retains the original source/view/model inventory; subsequent
verifier-only repairs do not change the cell views or either model file.

| Check | Observed result |
|---|---|
| Single-cell canonical DRC / antenna | 41/41 clean for both |
| KLayout LVS / extracted function | 37/37 logic cells pass |
| Independent KLayout-Netgen / Magic-Netgen LVS | 37/37 pass in the fresh corrected full run |
| GDS boundary and published LEF pin geometry | 41/41 agree |
| Row / narrow-gap matrix | 3362 lateral R0/R0 + R0/MY cases, 1681 stacked R0/MX cases and 328 filled-gap cases; DRC 0, ANT 0 |
| Fresh KLayout extracted views | 37 `spice/*.layout.sp` files copied byte-for-byte from successful final-ledger extraction |
| Corrected full capacitance-PEX function/timing and actual RTL/LEF readers | PASS: 37/37 logic cells; complete verifier accepts all 41 cells |
| All-six continuous-retention numerical qualification | PASS: 72 cases / 144 load observations; all six cross-integrator/step matrices pass; `electrical_guard20_space_recovered/summary.json` is `DIAGNOSTIC_PASS` |
| Environmental function sensitivity | 66/66 loaded observations and 5/5 DFFSR no-external-load release checks pass; nominal extracted R/C, not calibrated PVT/retention signoff |
| Fresh intrinsic research characterization | 1464 delay points, 35 cells, 268 tables, 77 pin capacitances; structural audit and actual OpenROAD reader pass |
| Consumer regressions | Complete current-source discovery PASS: 38 tests, zero failures/errors/skips, including real passive stiff-RC integration, all-net-RC 50 ps DFF retention and both three-state regressions |

`verification.json` is the authoritative physical/function ledger.
`PHYSICAL_VERIFIED_NOT_CHARACTERIZED` does not qualify signoff timing;
the separate partial research view does not change that boundary.
The manifest retains generation-time candidate status, not a qualification
claim. The completed full gate and reviewed numerical repair qualify an
experimental upgrade only. Formal Liberty and vendor signoff remain open.

The current same-source qualification passes all six twelve-case matrices,
54 method/step comparisons and 108 comparison-load rows. Maximum initialized
source-energy relative deltas (net/gross/positive/negative) are
0.5244% / 0.2639% / 0.3485% / 0.7087%; maximum quiet-current deltas
(AC RMS/mean/peak-to-peak) are 0.7952% / 0.1771% / 2.8422%.
Every value is below the unchanged 5% comparison gate.
Each bit is continuously retained for at least 20 us after the final real
input/control transition settles. Current/KCL/charge, energy identities and
actual accepted-step/time coverage pass independently for every load.
Internal-node and per-MOS Vgs/Vgd/Vds/Vbs extrema are measured over one
full-duration 0.1 ns/default-trap/200 ps run per cell at both loads; they
are not claimed for the other numerical cases or as absolute stress safety.

The repair replaces circuit-intrusive bias observers with post-run vector
reductions and emits 16 collinear segments per unchanged PWL ramp, followed
by geometrically spaced same-valued knots within the existing 20 ns
observation margin. It changes neither circuit/model/geometry nor solver
tolerances, global maximum steps, rail/retention windows or acceptance gates.
Code review and bounded causal-method review pass after scope corrections.
The full all-six result, rather than the earlier POS-only pilot, closes the
installation blocker. `electrical_guard20_independent_gate_check.json` binds
the exact report/source hashes; `release_input_guard_guard20_prepublication.json`
checks core views, all three model dependencies, 31 tool files and backups.

The initial `electrical_corrected/` matrix remains `DIAGNOSTIC_FAIL`:
72 single cases passed but every aggregate comparison failed. Its deeper
raw-waveform/quadrature and strict-accuracy investigations covered POS/NEG
or POS alone, not all six. They remain historical causal evidence in
`energy_convergence_findings.json`, `quiet_current_findings.json` and
`strict_accuracy_diagnostic/`; those traces are not the current baseline.

Spack Xyce 7.10 crosscomparison is diagnostic, not backend equivalence:
32 DC points differ by up to 15.60%; ignored nonzero BSIM3 parameters alter
model semantics. All sixteen native transient load observations are
functionally correct, but NEG/trap/50 ps/20 fF fails instantaneous KCL.
Its ngspice reference traces are pre-repair, and its passive RC errors
prevent treating it as numerical golden. See `xyce_crosscompare_findings.json`.
Lossless trace archival retains original accepted-point bytes in adjacent
gzip files, with CRC/decompressed SHA/length receipts in the archival manifest.

## Area budgets

The common budget is one instance of each of 30 combinational and four
storage cells, measured from GDS prBoundary rectangles. The prestorage
baseline already includes the earlier combinational optimization.

| Group | Cells | Prestorage 9T (um2) | Native-storage 9T (um2) | Vendor 12T (um2) |
|---|---:|---:|---:|---:|
| Common logic | 34 | 24,019.2 | 21,168.0 | 22,464.0 |
| Combinational | 30 | 15,638.4 | 15,638.4 | 17,049.6 |
| Storage | 4 | 8,380.8 | 5,529.6 | 5,414.4 |

Common area falls 11.87% from prestorage and is 5.77% below the vendor
catalogue. Storage alone remains 2.13% above 12T. The generated LATCHX1
preserves independent EN/ENB hold behavior, unlike the vendor single-enable
latch. The prestorage DFFSR has the recorded asynchronous-release defect;
its area is historical, not acceptance-equivalent functionality.
These footprints do not prove equal drive, global minimality or block PPA.
`area_budget.json` records the input hashes and per-cell/layer measurements.

## Native storage widths and behavior

9T denotes routing-track height, not transistor count. All six cells remain
27 um tall and retain their public pins.

| Cell | Prestorage width (um) | Native width (um) | Native MOS |
|---|---:|---:|---:|
| DFFPOSX1 | 76.8 | 44.8 | 18 |
| DFFNEGX1 | 76.8 | 44.8 | 18 |
| DFFSRX1 | 99.2 | 70.4 | 26 |
| LATCHX1 | 57.6 | 44.8 | 16 |
| LATCHNAND1 | 35.2 | 28.8 | 10 |
| LATCHSRX1 | 57.6 | 41.6 | 14 |

- Ordinary DFFs use two native transmission-gate stages and a shared clock
  inverter, with diffusion shared within each row-packed stage.
- The dual-enable latch is transparent only at EN=1, ENB=0; 00/01/11 must
  retain either bit. The single-enable helper retains its historical
  LATCHNAND1 public name, not the old NAND-loop implementation.
- Active-low set has priority over reset. Both DFFSR stages are clamped;
  ordered or simultaneous asynchronous release without a new effective
  clock edge holds the forced value even against opposite D.
- Feedback is complementary switched static feedback, not a ratioed keeper.
  The previous keeper failure is not evidence that TG storage is impossible.
- SR reset buses stop at y=26.4 um. The rejected y=26.6 um route produced four
  stacked-MX MET2 violations; that failed candidate was not published.
- The preceding combinational corrections remain: native AOI22, shared
  XNOR/HA/FA parity, real TG/MUX switches, and extracted checks of both HA/FA
  outputs. No combinational cell geometry changed in this storage phase.

## Controlled routing and cell geometry

`routing_prestorage/` and `routing_native/` both completed with the same
generated metal-only technology LEF, engine/settings, 512 x 270 um core,
ten rows and 74 fully loaded logic instances. The pre-fill connectivity hash
is `4951c5154b7610ccd9182f4decd7ffbd3477ed1f125804a802416dfbe394d654`.
Logic area/utilization exclude native fillers.

| Measure | Prestorage | Native storage |
|---|---:|---:|
| Logic instance area (um2) | 53,740.8 | 46,828.8 |
| Utilization | 38.875% | 33.875% |
| Native filler instances | 268 | 283 |
| Global-route vias | 282 | 265 |
| Estimated wirelength (um) | 8,704.78 | 8,658.07 |
| Mean / max placement displacement (um) | 15.447 / 51.007 | 18.330 / 49.154 |
| Detailed-route wirelength (um) | 11,070 | 10,935 |
| Detailed-route vias | 332 | 324 |
| Placement / global overflow / detailed-route violations | 0 / 0 / 0 | 0 / 0 / 0 |
| Streamed native whole-GDS DRC / antenna | 0 / 0 | 0 / 0 |

Both streams preserve the original native macro geometry by layer XOR.
Area, wirelength and via metrics improve, but mean placement displacement
increases; this is not a uniformly improving placement metric. The fixture
is signal-only: no PDN, CTS, STA or powered/timed 12T comparison.

Catalogue cell geometry totals below are one instance of each registered
cell, including power rails/overhang, not routed block metal:

| Geometry | Prestorage | Native storage |
|---|---:|---:|
| MET1 area (um2) | 13,872.955 | 11,703.295 |
| MET2 area (um2) | 3,275.130 | 2,565.010 |
| MET3 area (um2) | 2,074.800 | 1,743.360 |
| VIA1 cuts | 197 | 213 |
| VIA2 cuts | 117 | 80 |

The VIA1 count increases; reduced area does not imply fewer cuts on every
layer.

## Retained failures and measurement-protocol repairs

The initial `full_verifier/` run failed three tri-state PEX timing checks;
TBUFX2 also measured 0.216393 V at a nominal-low sample only 18 ns after
disable under the opposite-data 100 kohm bias. A same-netlist/model/settings
diagnostic measured about 1.006 uV after 198 ns: this was off-state settling,
not a static isolation failure. Settled functional plateaus are now 200 ns,
with unchanged edges, bias, output load and rail thresholds. Actual
enable/disable timing is separately measured for both data bits and three
loads; these are bias-dependent diagnostics, not intrinsic Liberty arcs.
`tristate_corrected_measurements/` passes all three cells.

The stopped original `electrical/` run retains six passing coarse-step and
six failing fine-step DFFPOS cases. At 50 ps, ngspice aborted at the redundant
constant final PWL knot, missing strict trace coverage; this was not accepted
as a numerical pass. `terminal_pwl_diagnostic/` removed only the equal-valued
terminal source knots and completed with the same tran endpoint, tolerances,
integration method and maximum step. The emitter now relies on SPICE's final
value hold instead; protocol/rail metadata and coverage guards are unchanged.
The current `electrical_guard20_space_recovered/` all-six matrix, not any
stopped, disk-interrupted, failed or POS-only snapshot, determines qualification.

## Open qualification

- The intrinsic research Liberty view has no formal state groups, complete
  setup/hold/recovery/removal, calibrated PVT timing, power or signoff coverage.
- MOS corner/supply/temperature diagnostics hold extracted R/C nominal.
  Vendor temperature calibration, RC temperature coefficients and absolute
  process bias/stress ratings are unavailable; observed overshoot is not
  declared safe.
- The relative corner base file `libs.tech/models/05cmos_mosfet_corner.lib`
  was additionally hashed at finalization in `release_input_guard.json`.
  It was not included in the original two-file model freeze; no unobserved
  pre-run byte-immutability claim is made for that dependency.
- A real 18T logic cell remains open; current 18T evidence is frame geometry
  only.
- Powered/timed 12T-vs-9T block PPA and Calibre/Assura DRC/LVS/PEX remain open.
- Cell names collide with vendor 12T names; namespace mixed-library imports.
  Vendor 12T data licensing remains unresolved.

## Historical records and superseded experiments

Everything below this point is an archived status/experiment record, including
the original heading levels and old pass/fail totals. Those snapshots predate
the current optimization and are retained for their dated evidence only; the
current installed status above and final `verification.json` take precedence.
In particular, the old "37/37 function" gate checked only FAX1.SUM and
missed its incorrect CO. The old purported lateral MY fixture used MX.
Those historical totals are not proof of corrected carry or true MY abutment.
Other dated per-cell reports in this directory also refer to pre-optimization
geometry unless explicitly replaced by a current final-run reference.

### Archived status snapshot, pre-optimization (2026-10-26)

The library covers all 38 vendor 12T functions (34 logic + 4 fill) plus TGX1,
LATCHSRX1 and LATCHNAND1 helpers. Every cell is installed with GDS/LEF/CDL/
Verilog generated together.

| Check | Result |
|---|---|
| GDS `prBoundary` vs LEF `SIZE` | 41/41 agree, all on the 3.2 um grid |
| Canonical KLayout DRC, single cell | 41/41 clean |
| Row matrix: 3362 lateral (R0/MY) + 1681 stacked (MX) | 0 items |
| KLayout LVS against the shipped CDL | 37/37 logic clean |
| Drain-extracted functional simulation | **37/37 pass** |

The 2026-10-25 LVS failures (`DFFSRX1`, `FAX1`, `HAX1`, `LATCHSRX1`,
`MUX2X1`) are all closed. What is *not* closed is function, and it is the
same class of defect the physical gate cannot see: a cell can be DRC- and
LVS-clean and still not compute.

No functional failures. `verification.json` is back to
`status = PHYSICAL_VERIFIED_NOT_CHARACTERIZED` with every check green, and that
label now means what it says: the cells compute, they are simply not
characterised for timing signoff.

### Why the storage cells were rebuilt on LATCHNAND1

The former `LATCHX1` experiment used a transmission gate with an always-on
keeper. Under `2.ACT.W1`, the minimum keeper width was 1.6 um, and the
measured keeper-ratio sweep found that this specific topology did not write.
That result does not establish that transmission-gate latches generally are
physically impossible; other keeper/control topologies are not ruled out.
`LATCHNAND1` replaced the failed implementation with a cross-coupled NAND
loop. The installed `LATCHX1` also uses that loop plus one INVX1 for `ENB`,
honouring the vendor pin contract without a transmission gate.

### Closed: async reset now dominates a transparent write (2026-10-26)

The symptom was that `RB` low left `Q` at 5 V while the latch was transparent
with `D = 1`, because `RB` only drove the `QB` leg:

    Q  = NAND3(n1, QB, SB)
    QB = NAND3(n2, Q,  RB)

With `RB` low, `QB` is forced to 1, so `Q` collapses to `!n1` - and `n1` was
still low from the transparent write. The fix is one input: `g1` became
`NAND3(D, EN, RB)`, so `RB` low forces `n1 = 1` and `Q = 0` regardless of the
clock. Verified on the extracted netlist: captures 1/0/1, async set to 1, async
reset to 0, all five samples pass.

Cost: `LATCHSRX1` 51.2 -> 57.6 um and `DFFSRX1` 96.0 -> 102.4 um.

Routing note for anyone touching this cell: six nets need a channel but only
five MET3 bands fit between y 12.5 and 26.5 at the legal 3.0 um via2 pitch.
`n2` therefore rides one MET2 lane under the pin band. Two 2.0 um risers would
have been 0.7 um apart at `g2.A` and `g2.Y` (x 17.6 and 20.3), so the lane drops
a VIA1 into the `g2.Y` MET1 strap at y 8.0, runs at y 7.0..9.0 - clear of every
riser, which start at 11.1 - and climbs to `g4.A`.

### Closed: `LATCHX1` is buildable on the NAND loop (2026-10-26)

`LATCHX1` is now 57.6 um: INVX1(ENB) + `NAND3(D, EN, ENBn)` +
`NAND3(n1, EN, ENBn)` + the cross-coupled pair. Both enable pins are real:
transparency needs `EN = 1` and `ENB = 0`, and either pin alone holds, so the
cell no longer silently ignores `ENB`. `Q` rides a MET2 lane for the same
six-nets-five-bands reason as above.

### Two harness bugs found while closing these cells

Both were in `tools/verify_sc_9t.py` and both produced false failures that
looked like cell defects:

1. `edge_low = name == "DFFPOSX1"` classified only the positive-edge flop as
   rising-edge, so `DFFSRX1` was stimulated as a falling-edge cell and its
   capture samples read Q one clock phase early. It now covers both `DFFPOSX1`
   and `DFFSRX1`.
2. The latch protocol selected every input whose name starts with `EN` and then
   appended a complement for `ENB`, so `ENB` got a PWL with duplicated,
   non-monotonic times. ngspice resolved it to the `EN` pattern, the latch
   stayed opaque, and the first transparent sample read the held value. `ENB`
   is now excluded from the generic loop.

The second harness bug meant the old TG `LATCHX1` was failing for two reasons
at once. Its measured keeper-ratio failure applies only to the tested
always-on, minimum-width-keeper topology; dropping that implementation was
appropriate, but is not evidence that every TG latch is physically impossible.

## Liberty (research-only), audited 2026-10-26

Rebuild path: `tools/rebuild_liberty.sh` waits for any in-flight
characterisation, folds the 2026-10-25 combinational points in (only the
sequential cells changed geometry, so their old tables remain valid), runs the
capacitance sweep if it is missing, regenerates the view and audits it.
`tools/audit_liberty.py` checks the view structurally: grid shape against
each `lu_table_template`, strictly increasing indices, no NaN or negative
delay, cell area against the LEF SIZE, signal pin count against the LEF, and
every capacitance either physical (0, 200] fF or explicitly marked
`UNMEASURED`.

Regenerated state (2026-10-26 10:35):

- **35 cells, 221 timing tables, 0 problems, 0 index violations.**
- Every cell's area now matches the LEF, including the rebuilt
  `DFFPOSX1` 2246.4 um2 (83.2 x 27), `DFFNEGX1` 2419.2 (89.6 x 27),
  `DFFSRX1` 2764.8 (102.4 x 27), `LATCHX1` 1555.2 (57.6 x 27),
  `LATCHSRX1` 1555.2 (57.6 x 27) and `LATCHNAND1` 1036.8 (38.4 x 27).
- `DFFPOSX1`, `DFFNEGX1`, `LATCHNAND1`, `LATCHX1`, `LATCHSRX1`, `DFFSRX1`,
  `AOI22X1` and `OAI22X1` are all present; the first five were absent from an
  earlier revision.
- Six cells remain out of the view on purpose: the four FILLs have no logic
  pins, and `TIEHIX1`/`TIELOX1` are constant cells with no input pin, so they
  have no timing arc to characterise. Their function and area still live in
  the LEF/CDL.
- One fabricated capacitance was dropped by the filter rather than published:
  `LATCHX1.D = 103419.6 fF`. A ramp on a pass-gate input integrates the whole
  channel, not a pin capacitance, so the pin is emitted with an
  `UNMEASURED` note instead of a number.

The characterizer had a deck bug worth recording: `VD` started its pulse at
2 ns, so the first two clock edges saw no data transition. A positive-edge flop
therefore produced **zero** clock-to-output arcs while `DFFNEGX1` scored only
because its capture edges fall later in the period. `VD` now starts at 0 ns and
four clock edges are scanned; re-characterising gave DFFPOSX1 3, DFFNEGX1 6,
DFFSRX1 6, LATCHNAND1 3, LATCHX1 4 and LATCHSRX1 3 clock-to-output points.

Timing for `LATCHX1`, `LATCHSRX1` and `DFFSRX1` is published even though those
cells fail the functional gate. A research view that silently omitted them
would be harder to reconcile against the LEF than one that carries numbers the
STATUS file marks as unusable.

## Area

| Summary | 9T | vendor 12T | ratio |
|---|---:|---:|---:|
| 38 same-function cells | 23 673.6 um2 | 23 616.0 um2 | 1.0024 |
| 34 logic cells | 22 809.6 um2 | 22 464.0 um2 | 1.0154 |

The 25% row-height reduction is cancelled by ten larger cells: AOI22X1 1.65x,
FAX1 1.62x, HAX1 1.50x, BUFX4 1.31x, XNOR2X1 1.25x, DFFPOSX1/DFFNEGX1 1.23x,
TBUFX1 1.13x, MUX2X1 1.05x, DFFSRX1 1.03x. There is no net density gain yet.

## Limits

- No Liberty, corners, PEX-based signoff, detailed routing or vendor signoff.
- Magic PEX timing arcs report negative tplh on several cells; timing numbers
  are not used as a gate.
- The cell names collide with the vendor 12T names; a mixed 12T/9T flow needs a
  `_9T` suffix or namespace.
- Vendor 12T/GPIO/MPW data licensing remains unresolved.
- The 18T double-height frame is a geometry-only mixed-row test.

## Widths, 2026-10-26 (authoritative; supersedes every later table in this file)

The three storage cells grew when they moved off the unusable TG latch. The
+2/+3/+5 site budgets quoted further down were set for routing fixes on cells
whose storage element was already broken, so they no longer apply.

| Cell | 2026-10-25 | Installed | Delta | Why |
|---|---:|---:|---:|---|
| LATCHX1 | 25.6 | **57.6** | +32.0 | NAND loop; ENB honoured through one INVX1 |
| LATCHSRX1 | 51.2 | **57.6** | +6.4 | g1 NAND3(D, EN, RB) so async reset dominates |
| LATCHNAND1 | - | 38.4 | new | four NAND2 gates at 9.6 each; no keeper ratio needed |
| DFFPOSX1 | 57.6 | **83.2** | +25.6 | INVX1 + two 38.4 LATCHNAND1 |
| DFFNEGX1 | 64.0 | **89.6** | +25.6 | + one INVX1 stage ahead of the DFFPOSX1 core |
| DFFSRX1 | 83.2 | **102.4** | +19.2 | 38.4 LATCHNAND1 master + 57.6 LATCHSRX1 slave |

The other 36 cells keep their 2026-10-25 widths; every cell is 27 um tall.
A 38.4 um NAND latch is the narrowest working form here, because NAND2X1 is
the only gate at 9.6 um and 2.ACT.W1 rules out a narrower TG keeper. Area
must be re-budgeted before any PPA claim.

## Widths chosen for the repaired cells

| Cell | Baseline | Installed | Sites added | Note |
|---|---:|---:|---:|---|
| AOI22X1 | 35.2 | 35.2 | 0 | MET2 crossing, no width change |
| TBUFX2 | 19.2 | 19.2 | 0 | gate split, no width change |
| LATCHX1 | 25.6 | 25.6 | 0 | feedback on MET2, no width change |
| DFFPOSX1 | 57.6 | 57.6 | 0 | fanouts on MET2, no width change |
| DFFNEGX1 | 57.6 | **64.0** | +2 | one extra INVX1 ahead of the proven chain |

Budget note: the original cap was +2 sites. On 2026-10-25 the user raised it to
**+3 sites (9.6 um)** for the remaining cells (MUX2X1, LATCHSRX1, DFFSRX1, FAX1,
HAX1). The 29 cells that already pass keep their exact widths.

## 2026-10-25 FAX1 pin defect (fixed, cell still open)

The C pin of FAX1 was declared at (54.6, 9.9, 56.6, 13.7), which sits inside the
OR2X1 gate's A pad (55.0, 10.3, 57.0, 11.2). The extracted netlist proved the
short, and moving the pin onto the second XOR's B input fixed it:

```text
before   * net 3 A,C          (C merged with A, XOR2#2.B floating)
after    * net 3 A   * net 13 C
```

C now sits at (32.6, 9.9, 34.6, 13.7), directly on XOR2X1 #2's B pad, with no
routing added. FAX1 DRC stays 0 and the cell width is unchanged at 89.6 um.

Two self-tied devices remain in FAX1, both at relative x = 6.1 of their
sub-cell, which points at the second gate of the first NOR2 and of the AND2:

```text
M$6   1 2 2 1   nmos4   at (6.1, 3.4)     gate == source == B
M$27 14 8 8 14  pmos4   at (79.7, 21.1)   gate == source == internal node 8
```

FAX1 therefore stays in `failures.lvs`: the pin short is gone, the
gate-to-diffusion ties are not.

## 2026-10-25 connectivity probe and the XOR2X1 MET2 wall

`audit/sc9t_2026-10-25/netcheck.py` builds a union-find over the polygons of
ACT / POLY1 / CONT / MET1 / VIA1 / MET2 / VIA2 / MET3, linking layers only
through the via layers and cutting ACT and MET1 by POLY1 exactly as the deck
does. It reports, for a probe point, every shape on that net.

### Measured: XOR2X1 has no free MET2 lane

```text
XOR2X1 MET2: (0.6, 8.4, 15.4, 10.4)   and   (3.8, 11.1, 18.6, 13.1)
```

Both cover the whole pin band of the cell, so the two nets they carry sit on top
of every B-input pad. A MET2 riser from a B pad therefore always lands on one of
them. That is what happens in FAX1:

```text
net of FAX1 B pad (8.0, 11.8) = 16 shapes, including
   MET2  3.80 11.10 18.60 17.80     <- _m3_bus riser merged with XOR2X1's nx track
   MET1  3.80  1.90  5.85 14.90     <- NOR2 output strap
   ACT   3.75  1.90  5.85  4.90     <- diffusion
```

so B ends up on a diffusion node and the extractor reports the tie
(`M$6 ... gate == source == B`). The same pattern is why the earlier attempt to
lift n2 inside LATCHSRX1 kept changing which node was shorted.

### Consequence for the remaining cells

`_m3_bus` (and `_via_rise`) may only tap a pad whose x-range is outside every
sub-cell's own MET2. For NAND2/NAND3/INV/NOR2 that holds - their MET2 is absent
or sits at y = 7.4..8.4 - but **XOR2X1 occupies the full band**, so any composite
built on XOR2X1 (FAX1 today, and any future adder) needs either a spare MET2 lane
inside XOR2X1 or a non-MET2 escape for its second input.

### Probe limitation

`netcheck.py` reproduced the XOR2X1 / FAX1 short exactly, but on HAX1 it reports
the A pin as a single isolated MET1 shape (0.60, 9.90, 3.25, 15.60) while the
extractor still sees A on a diffusion, and on HAX1 the two tied devices are
`M$8` (3.5, 4.9) and `M$14` (6.1, 21.1) with gate == drain == A. So the deck has
at least one additional connection rule (an implant or device-terminal connect)
that the probe does not model. Treat the probe as a fast locator, not as a
substitute for the LVS deck: a "separate" verdict is only binding when the
extracted netlist agrees.

## Remaining LVS blockers (measured 2026-10-25)

Every remaining cell is blocked by a constraint outside the current
authorisation (+2 sites, canonical deck, no change to the 29 passing cells).
Each row below is backed by an extracted netlist or a DRC report from this
session.

| Cell | Measured blocker | What it needs |
|---|---|---|
| FAX1 | C pin used to sit on OR2.A (fixed). Remaining: XOR2X1's MET2 fills the whole pin band, so a B-input riser always lands on its nx track - `netcheck.py` shows the composite B net merging with the NOR2 output strap and a diffusion. | XOR2X1 needs a free MET2 lane, which is impossible while the only via window (y 11.7..12.5) is covered by nx. |
| HAX1 | Two gate-to-diffusion ties, both at relative x = 6.1. Moving the A fanout from MET1 (cut at every poly stripe) to MET3 removed one tie (2 -> 1) and kept DRC 0, but the last tie survives because a `_m3_bus` M1 pad lands on a NAND2 PMOS middle-node column (contacts at x 4.8, y 18.9..21.3). | The tap positions of the n1 bus must be re-derived from the real NAND2 contact map (A gate 1.7,10.8 / B gate 7.9,10.8 / PMOS mid 4.8). |
| LATCHSRX1 | n2 cannot use an MET1 bridge across the cell (cut by POLY). Moving it to MET2 was verified to restore n2 as its own node, but the g2 A pad still shorts to the core output diffusion through the route `(16.6, 6.9, 18.6, 10.4)` that runs into the diffusion band. | Rework the g2 A fanout onto the n1 MET3 bus (add tap x = 17.6). |
| DFFSRX1 | Depends on LATCHSRX1's routing. | Follows LATCHSRX1. |
| MUX2X1 | Needs about 35.6 um for the four-terminal S net against 22.4 um available. | +5 sites, i.e. beyond the +2 authorisation. |

## MUX2X1 redesign constraints (derived 2026-10-25, after +5 sites authorisation)

The cell is not width-limited in the way the earlier note assumed: the pin band
already fits, and what fails is that every long S or SB route crosses either the
POLY control bars (MET1 is cut there) or the other net's via.

Rules that drive the layout, read from the canonical deck:

```text
9.VIA1.W   VIA1 exactly 0.8 x 0.8
9.VIA1.S1  VIA1 to VIA1 >= 0.8 (edge to edge)
9.VIA1.E1  VIA1 to MET1 >= 0.6
9.VIA1.E3  VIA1 to MET2 >= 0.6
9.VIA1.S   VIA1 to CONT >= 0.6
8.MET1.S1  MET1 to MET1 >= 0.8
```

Consequences:

* A M1 pad that has to host both a VIA1 and a VIA2 (to move a net from MET1 to
  MET3) must be at least 0.6 + 0.8 + 0.8 + 0.8 + 0.6 = 3.6 um wide, and the two
  vias may not be stacked at the same point (`11.VIA2.S_Stack` fires).
* The S net has taps on the NMOS gate-1 bar (CONT at 10.0, 9.0), on the PMOS
  gate-2 bar (CONT at 10.0, 17.8), on its pin (9.1..10.9, y 10..13.7) and on the
  inverter input (16.6..18.6 once the inverter moves to 25.6). The SB net owns
  the VIA1 window at x 12.1..13.9, so S's MET2 lane cannot pass that x range in
  y 11.1..13.1.
* The workable topology is therefore: S exits downward on MET2 at y 8..10 (the
  gate-1 bar pad already reaches y 8.1, and MET2 over POLY is allowed) and runs
  right to the inverter input; SB keeps the pin-band MET2 window at
  x 12.1..13.9 and rises above y 13.7 only. That separation avoids both the
  POLY cut and the S/SB crossing.

This has not been implemented yet; the library is unchanged at
`269adb9e` (31/36).

### MUX2X1 first reroute attempt (reverted, DRC 22)

The planned S-below / SB-in-band split was implemented and failed with 22 DRC
items, all in two families. Both are properties of this cell, not of the plan:

1. The control bars are POLY1, and the M1 pads that contact them are cut by
   POLY1 in the LVS deck. A pad drawn 14.6..16.2 (1.6 um tall) therefore cannot
   host a VIA1: `7.CONT.E3` and `9.VIA1.E1` both fire on the 0.4 um leftover.
   Every pad that carries a via has to be at least 2.0 um tall *outside* the bar
   rectangle, so the via must sit on the pin-band pads only, never on the bar
   pads.
2. The bar contacts sit at (10.0, 9.0), (10.0, 17.8), (13.0, 15.4) and
   (13.0, 22.3); a VIA1 within 0.6 um of them violates `9.VIA1.S`
   ("VIA1 to CONT space >= 0.6"), which fired three times
   (`9.VIA1.S_Stack`) for vias placed on top of those contacts. The S and SB
   vias must be offset in y from the bar contacts by at least 0.6 um.

Also found: the S pad at x 9.0 is only 0.7 um from the B strap at 6.3..8.3, and
`8.MET1.S1` needs 0.8, so the S column has to start at x >= 9.1.

The cell is therefore still at its original 22.4 um layout and the library is
unchanged at `269adb9e` (31/36).

## 2026-10-25 LATCHSRX1 closed: 31/36 -> 32/36

LATCHSRX1 now passes DRC (0 items) and KLayout LVS, at its original 51.2 x 27 um.
The library ledger reports `klayout_lvs = PASS 32/36` with
`failures.lvs = [DFFSRX1, FAX1, HAX1, MUX2X1]`, `drc_single = 40/40`,
`size_vs_lef = 40/40` and `row_matrix = 0`. Installed GDS `58647d3a...`.

Two independent shorts were removed and two nets were rebuilt on MET3:

| Defect | Evidence | Fix |
|---|---|---|
| EN bridged by MET1 stubs `(7.0,6.9,9.0,10.4)` and `(16.6,6.9,18.6,10.4)` that bottomed out on the NAND2 source/drain contacts at y = 6.7..7.3 | `M$ ... gate == source == n1` | EN on MET3, taps at x = 8.0 and 17.6, band 23.4 / trunk 22.8..24.0 |
| n2 carried by the MET1 bridge `(13.4,14.6,44.2,15.6)`, which crosses the NAND3 gate-distribution metal at y = 13.9..14.9 | `M$3 ... gate == SB` (the bridge also touched g3.C) | n2 on MET3, taps at g2.Y x = 14.4 and g4.A x = 43.2, band 20.0 / trunk 19.4..20.6 |

Two layout rules learned here and worth reusing:

* `_m3_bus` draws per-tap MET3 pads of `via2_y +- 1.0` in addition to the trunk,
  so the *pads* set the spacing, not the trunk. The n2 pad reached 21.0 while
  the EN trunk started at 21.8, which is a 0.8 gap and violates `12.MET3.S1`.
  Trunks 1.2 apart are not enough: `via2_y` values must differ by at least 2.4.
* Removing the offending MET1 routes is not free: ablating them changed the
  short pattern instead of clearing it, because they also carry the D and CLK
  distribution.

## 2026-10-25 DFFSRX1 progress (not closed)

DFFSRX1 places INVX1 + LATCHX1 + LATCHSRX1 at x = 32 and pulls CLK across the
whole cell. Three measurements, each verified with the deck:

1. `m2_routes` carried CLK at `(0.6, 13.9, 41.0, 14.9)`, which crosses the MET2
   risers that LATCHSRX1 now owns (n1 at 36.3..37.3, EN at 39.0..41.0). This
   shorted CLK to n1. Lifting CLK to `(0.6, 23.0, 41.0, 24.0)` - above the
   tallest riser, which ends at 24.4 - keeps **DRC at 0** and removes the tie.
2. The MET1 route `(4.0, 7.9, 11.5, 8.9)` shorted D to a diffusion inside
   LATCHX1 (`gate == source == D`); deleting it clears that tie.
3. Extending the CLK vertical from `(13.6, 13.4, 15.6, 15.6)` to
   `(13.6, 13.4, 15.6, 24.0)` reaches LATCHX1's ENB pad and clears the
   CLK-to-LATCHX1 tie.

After 1 + 2 + 3 the cell is down to **one** tie: the PMOS at (38.1, 21.1) reads
`drain = VDD, gate = CLK, source = CLK`, i.e. the PMOS source diffusion of
LATCHSRX1's g1 is on CLK. LATCHSRX1 alone is clean, and no parent MET1 comes
within 4 um of that device, so the remaining coupling is not yet explained. The
three changes were reverted rather than shipped, and the library stays at
`58647d3a` (32/36).

### DFFSRX1 slave-shift experiment (reverted)

Moving the slave latch from x = 32 to x = 34.8 (width 83.2 -> 86.0, still inside
the +2 site budget) and rerouting CLK on the upper lane produced DRC 3
(5.NSD.S1 and 6.PSD.S1 at the new 2.8 um implant gap, 10.MET2.S1) and changed
the tie pattern to two PMOS devices instead of one. Reverted; the library stays
at 32/36 with GDS 58647d3a.

## 2026-10-25 HAX1 rebuild (DRC 0, one tie left; not shipped)

HAX1 was rebuilt with one MET3 band per net instead of two mixed buses. The
measured NAND2 metal map that drives the tap list:

```text
A pad 0.6..2.6   Y pad 3.8..5.8   B pad 7.0..9.0
gate contacts at (1.7, 10.8) and (7.9, 10.8)
PMOS Y contact at x 4.8, VDD straps at 1.0..2.8 and 6.8..8.6
```

Bands used (via2_y, trunk), all inside the 27 um row:

```text
A   13.5  (12.5..14.5)  taps 1.6, 11.2
n1  16.5  (15.5..17.5)  taps 8.0, 14.4, 30.4, 40.4
B   19.5  (18.5..20.5)  taps 17.6, 27.2
n2  22.5  (21.5..23.5)  taps 4.8, 20.8
n3  25.5  (24.5..26.5)  taps 24.0, 36.8
```

Result: **DRC 0** with all six pins separate, one tie left - the PMOS at
(6.1, 21.1) reads `drain = VDD, gate = n2, source = n2`, i.e. g1's B gate ends
up on the Y net. The n1 tap at x = 8.0 sits on the B pad (7.0..9.0) and the n2
tap at x = 4.8 on the Y pad (3.8..5.8), and those pads are 1.2 um apart, so the
merge is not explained by the bus geometry.

Two rules worth keeping:

* The INVX1 A pad cannot host a VIA1 at its natural y: the core has a contact at
  (x 1.4..2.0 of the pad, y 11.9..12.5), so the tap must use `pad_bottom = 10.4`
  (VIA1 11.0..11.8) to keep the 0.6 spacing. Using 11.1 reproduces
  `9.VIA1.S`.
* `_m3_bus` tap tuples take `(x, pad_bottom)`; the third element is the riser
  bottom, which lets a tap enter above an obstacle.

The rebuild was reverted; the library is unchanged at `58647d3a` (32/36).

## 2026-10-25 HAX1 closed: 32/36 -> 33/36

HAX1 now passes DRC (0 items) and KLayout LVS at its original 44.8 x 27 um.
Ledger: `klayout_lvs = PASS 33/36`, `drc_single = 40/40`,
`size_vs_lef = 40/40`, `row_matrix = 0`, installed GDS `89080625...`.

The cell was rebuilt with one MET3 band per net and no MET1 bridges:

```text
A   13.5  (12.5..14.5)  taps 1.6 (pin), 11.2 (g2.A)
n1  16.5  (15.5..17.5)  taps 8.0 (g1.B), 14.4 (g2.Y), 30.4 (g4.A), 40.4 (INV.A)
B   19.5  (18.5..20.5)  taps 17.6 (g2.B), 36.8 (g4.B)
n2  22.5  (21.5..23.5)  taps 4.8 (g1.Y), 20.8 (g3.A)
n3  25.5  (24.5..26.5)  taps 27.2 (g3.B), 33.6 (g4.Y)
```

Four defects had to be removed, each proven by the extracted netlist:

1. The MET1 bridge `(13.4, 14.6, 21.8, 15.6)` + `(19.8, 13.7, 21.8, 15.6)`
   merged g2.B with g3.A, i.e. net B with net n2. Both are gone; every
   inter-gate net now runs on its own MET3 band.
2. The two buses had **B and n3 swapped**: B was tapping g3.B (27.2) and n3 was
   tapping g3.Y (24.0), which shorted SUM to n3. Correct: B = g2.B + g4.B
   (17.6, 36.8), n3 = g3.B + g4.Y (27.2, 33.6).
3. The INVX1 A tap needs `pad_bottom = 10.4`, not 11.1: the core has a contact
   at y 11.9..12.5 inside that pad, and a VIA1 at 11.7..12.5 fires `9.VIA1.S`.
4. No MET1 route may dip into the y < 9.9 band: the NAND2 source/drain contacts
   reach y 7.3 and the deck's MET1 rules then tie the gate to the diffusion.

## MUX2X1 barrier (measured 2026-10-25)

Extracted netlist of the current cell:

```text
M$1 4 2 3 1   nmos  d=Y  g=S  s=A     TG1 correct
M$2 5 2 4 1   nmos  d=B  g=S  s=Y     TG2 correct
M$3 2 2 1 1   nmos  d=S  g=S  s=VSS   inverter input shorted to its output
M$4 2 2 6 6   pmos  d=S  g=S  s=VDD   same
```

The inverter is shorted by the MET1 run `(12.1, 16.2, 21.8, 17.2)`, which spans
both the input and the output straps of the INVX1 at x = 16.

That run cannot simply be deleted, because the two control bars cannot host any
VIA1 at all: each bar pad is 1.6 um tall (14.6..16.2 and 17.0..18.6) while a via
needs 0.8 + 2 x 0.6 = 2.0 um, and the 0.8 um gap between the bars leaves no room
to grow them. Widening the bars in y is the prerequisite for moving S and SB to
MET2/MET3, i.e. MUX2X1 needs its control-bar stack redesigned (bar pitch from
2.4 um to at least 3.4 um, or the pads extended outside the POLY rectangle in x
with an extra POLY arm).

Nothing was shipped; the library remains at `89080625` (33/36).

## MUX2X1: only 4 of 6 devices extract (measured 2026-10-25)

After trimming the MET1 run that shorted the inverter, the extracted netlist is
correct for what it contains:

```text
M$1 4 2 3 1  nmos  d=Y  g=S  s=A      TG1 NMOS  correct
M$2 5 2 4 1  nmos  d=B  g=S  s=Y      TG2 NMOS  correct
M$3 6 2 1 1  nmos  d=SB g=S  s=VSS    inverter NMOS correct
M$4 6 2 7 7  pmos  d=SB g=S  s=VDD    inverter PMOS correct
```

but the CDL requires six devices:

```text
X1 S SB VDD VSS INVX1      MN0 Y S A  MP0 Y SB A  MN1 B SB Y  MP1 B S Y
```

The two **pass-gate PMOS devices never extract**. The geometry is present
(PMOS ACT 0.5..8.3 x 18.1..24.1, POLY stripes 2.55..3.05 and 5.55..6.05 crossing
it, PSD 17.6..24.6, NWELL 16.7..28.4), so the blocker is in the drawn PMOS pass
gate itself, not in the routing. That is a deeper defect than the control-bar
via constraint recorded earlier, and it must be solved before MUX2X1 can pass
regardless of how S and SB are wired.

The trim was reverted; the library stays at `89080625` (33/36).

### MUX2X1 root cause: the gate poly is not split

Comparing the only passing pass-gate cell with MUX2X1 shows the defect directly.
The deck extracts a transmission gate only when its NMOS and PMOS halves have
separate gate nets, and TGX1 draws them as two poly fragments:

```text
TGX1   POLY1: (3.4, 1.4, 6.0, 7.8)      NMOS gate, stops above the NMOS ACT
             (5.5, 15.0, 8.6, 24.6)     PMOS gate, starts above the pin band
MUX2X1 POLY1: (2.55, 1.4, 13.9, 24.6)   ONE continuous stripe through both ACTs
             (16.9, 1.4, 19.45, 24.6)   inverter gate
```

A continuous stripe ties the NMOS gate (S) to the PMOS gate (SB) of the same
pass gate, so S and SB are one net; the two pass-gate PMOS then have their gate
on the source net and never satisfy the deck's device condition, which is why
only 4 of the 6 devices extract. The control-bar y positions (8.2 / 14.6 / 17.0
/ 21.5) were an attempt to give each half its own bar, but without splitting the
stripe the bars are all one poly net anyway.

Fixing MUX2X1 therefore means redrawing the gate stripes as TGX1 does - each
stripe in two fragments, joined only to its own control bar - plus two bars per
diffusion type at 2.0 um pitch so the bars can host VIAs. That is a full cell
rewrite, not a routing change.

### MUX2X1 rewrite plan (coordinates derived, not yet built)

Following TGX1's split-gate pattern, the four gate segments and their bars:

```text
N1 (TG1 NMOS, net S)   poly (2.55,1.4)-(3.05,8.6)   bar (1.0,6.8)-(4.8,8.8)
N2 (TG2 NMOS, net SB)  poly (5.55,1.4)-(6.05,6.0)   bar (6.05,4.0)-(9.8,6.0)
P1 (TG1 PMOS, net SB)  poly (2.55,16.0)-(3.05,24.6) bar (1.0,16.0)-(4.8,18.0)
P2 (TG2 PMOS, net S)   poly (5.55,20.0)-(6.05,24.6) bar (6.05,22.0)-(9.8,24.0)
```

Each bar is 2.0 um tall so it can host a VIA1, with the POLY contact at one end
and the via at the other (they need 0.6 um between them):

```text
N1 contact (1.8, 7.8)   via (3.8, 7.8)
N2 contact (9.2, 5.0)   via (7.2, 5.0)
P1 contact (1.8, 17.0)  via (3.8, 17.0)
P2 contact (9.2, 23.0)  via (7.2, 23.0)
```

The bars were checked against each other and against the opposite stripe: the
left bars reach x = 4.8 (0.75 from stripe 2 at 5.55) and the right bars start at
6.05, so no bar ever touches the other gate stripe.

What remains open is the S/SB distribution. S needs N1 (y 7.8), P2 (y 23.0) and
the S pin; SB needs N2 (y 5.0), P1 (y 17.0) and the inverter output at x 20.9.
A single MET2 column cannot serve both without violating the 1.2 um MET2
spacing (the last attempt hit 0.9), so S and SB need one MET3 band each, with
`via2_y` values at least 2.4 apart as measured on LATCHSRX1.

### MUX2X1 riser budget (measured on paper, 2026-10-25)

The split-gate plan needs seven MET2 risers (S: N1, P2, pin, inverter input;
SB: N2, P1, inverter output). With 2.0 um risers (the minimum that can enclose a
VIA1 by 0.6) and the 1.2 um MET2 spacing, seven risers need
7 x 2.0 + 6 x 1.2 = 21.2 um of x, while the cell is 22.4 um wide and the bars
only span 0.4..11.5. Two consequences:

* The left bars (N1 at y 6.8..8.8 and P1 at y 16.0..18.0) share the same x span,
  so their vias must sit 3.2 um apart: with bars 0.2..5.0 the pair is via 1.0 and
  via 4.2, giving risers 0.0..2.0 and 3.2..5.2 - a 1.2 um gap, exactly the rule.
* The right bars (N2 at 5.2..7.2 and P2 at 22.0..24.0) need via 7.2 and via 10.4
  on bars that must extend to 11.5, and the bars cannot dip below y 4.9 (the
  NMOS ACT top) or they would form a parasitic channel.

MUX2X1 therefore has no slack: every bar, via and riser has to land on the few
free coordinates listed above, and both nets then need one MET3 band each with
`via2_y` at least 2.4 apart. This is a full redraw of the cell, and it is the
reason the cell is still in `failures.lvs` at 33/36.

### MUX2X1: the last two risers collide

Carrying the plan further, the two left bars both need their riser in the same
column: N1 (net S) at x = 3.6 and P1 (net SB) at x = 3.6. They must differ by at
least 3.2 um (two 2.0 um risers plus 1.2 um spacing), and the left bars only
span 0.2..5.2 before they come within 0.35 um of the second gate stripe at 5.55.
Moving P1's riser left to 1.2 gives 0.4 um to N1's riser, still short of 1.2.

A vertical MET2 run cannot escape through the pin band either: the A, Y and B
pads occupy x 0.4..2.4, 3.3..5.3 and 6.3..8.3 between y 10 and 13.7, and the S
pin via needs y 12.1, so no second lane is available at that height.

Conclusion: MUX2X1 needs either a wider cell (one more site would give the
0.8 um the two left risers are missing) or the S/SB control bars moved to the
right of the gate stripes. Its current width is 22.4 um; +3.2 um keeps it inside
the +2 site budget that the objective allows for repaired cells.

### MUX2X1 split-gate rewrite, first build (reverted, DRC 24)

The cell was rebuilt at 25.6 x 27 um (one extra site) with four split gate
fragments and four bars, and with the pin band respaced to A 0.4..2.4,
Y 5.05..7.05, B 9.8..11.8, S 12.8..14.8 (the gate stripes moved out to x 3.15
and 8.45 so the bars have room):

```text
poly  (3.15,1.4)-(3.65,9.0)     bar N1 (0.0,6.8)-(7.5,8.8)     net S
poly  (8.45,1.4)-(8.95,6.0)     bar N2 (8.95,4.0)-(12.4,6.0)   net SB
poly  (3.15,16.0)-(3.65,24.6)   bar P1 (0.0,16.0)-(7.5,18.0)   net SB
poly  (8.45,20.0)-(8.95,24.6)   bar P2 (8.95,22.0)-(14.5,24.0) net S
```

MET1 pads were added over each bar so the POLY contact (one end) and the VIA1
(the other end) share one MET1 net. The first build reports 24 DRC items, mostly
`9.VIA1.E3` / `9.VIA1.E1` / `9.VIA1.bad1` (enclosure) plus `3.PL1.S3` / `S4`
(poly spacing 0.1 um between the P1 bar top edge at y = 18.0 and an edge at
y = 18.1) and `7.CONT.S2/S3_N`. The poly-spacing pairs need a visual pass on the
P1/P2 bar geometry before the next attempt; the design is otherwise in place.

Reverted; the library is unchanged at `89080625` (33/36).

### DFFSRX1: the CLK route over the slave latch (measured 2026-10-25)

`audit/sc9t_netcheck.py` (kept outside the evidence directory so a ledger re-run
does not delete it) shows what the parent does to the slave:

```text
net at the slave g1 PMOS middle node (36.8, 21.1)  -> 29 shapes, including
   MET1 35.75 3.70 37.80 22.20      the slave Y strap
   MET1 39.00 9.90 41.00 13.70      the slave EN pad
   VIA1 36.40 11.70 37.20 12.50     the n2 riser
   VIA1 39.60 11.70 40.40 12.50     the EN riser
```

so the parent's CLK route `(0.6, 13.9, 41.0, 14.9)` crosses the n2 riser at
x 35.8..37.8 (which spans y 11.1..14.6) and shorts CLK to n2. Lifting CLK to
`(0.6, 23.0, 41.0, 24.0)` with a vertical at x 0.6..2.6 does separate those two
points in the probe, but the cell then reports `DRC 1` and still has three ties,
so the lift alone is not sufficient; the combination that produced a single tie
(lift + delete `(4.0,7.9,11.5,8.9)` + extend the LATCHX1 CLK vertical to y 24)
also leaves `M$16` with `gate == source == CLK`.

The probe reports those two points as separate in that build while the extractor
still merges them, so the last coupling is not in the drawn metal the probe
models. All experiments were reverted; the library stays at `89080625` (33/36).

## 2026-10-25 FAX1 closed (pending ledger)

FAX1 reaches DRC 0 and LVS PASSED at its 89.6 x 27 um footprint, after two
changes that also touched XOR2X1 (which still passes its own DRC and LVS):

1. **XOR2X1's nx track left the pin band.** It used to run at y 11.1..13.1 over
   the whole cell, so any composite lifting the B pad at x 7..9 landed on it.
   The track now rises through short stubs at x 4.3..5.3 and 17.1..18.1 to a
   horizontal at y 19.0..20.0, leaving the pin band free.
2. **FAX1's bands were re-stacked** to A = 13.8 (trunk 12.8..14.8),
   B = 16.8 (trunk 16.2..17.8), s1 = 22.6, all at least 1.0 um apart, and
   **o1 -> AND2.B moved from MET1 to MET3** (band 25.4, trunk 24.8..26.0): the
   old MET1 bridge at y 14.6..15.6 tied the AND2 B gate to its own diffusion
   (`M$27 15 10 10 15`).

Same-net spacing note for future cells: a `_m3_bus` tap's pad is always
`via2_y +- 1.0`, so two bands need their `via2_y` at least 3.0 apart to satisfy
`12.MET3.S1`, and a VIA2 must be at least 0.9 above a VIA1 in the same column.

## 2026-10-25 DFFSRX1 clock rework (attempts, reverted)

Three controlled experiments on top of the verified 34/36 source:

| Change | DRC | Devices extracted | Ties |
|---|---|---|---|
| none (installed) | 0 | 32 | M$8, M$9, M$16 |
| CLK lifted to y 23..24 + m->D on MET2 + widened m pad + CLKB route raised to 8.6 | 0 | 28 | M$7 |
| same, but CLKB route left at 7.9 and m->D left on MET1 | - | 28 | M$7 |

The device count drops from 32 to 28 as soon as the CLK lane moves, which means
the master latch's transmission gates lose their clock: four devices disappear.
The vertical `(13.0, 13.4, 15.0, 24.0)` does cover the ENB via at (14.2, 14.6)
and the horizontal reaches the slave EN riser, so the break is in LATCHX1's
other clock, not in the geometry that was changed. Reverting restores 32 devices
and the three original ties.

**Lesson for the next attempt**: change only the CLK-to-slave segment and leave
LATCHX1's two clock pads on the original y = 13.9..14.9 lane; the slave coupling
comes from that lane crossing n2's riser at x 35.8..37.8, so the fix must be a
*jog* around x 35.8..37.8 rather than a lift of the whole lane.

Also recorded: MET1 over POLY1 is **not** cut by the LVS deck. NAND2X1's A pad
sits on its poly T-arm and still connects, and re-running the probe with that
cut removed makes it agree with the extractor on FAX1 and DFFSRX1.

### DFFSRX1: the correct device count is 28, and the jog does not help

Correction to the previous entry: DFFSRX1 legitimately extracts **28** devices
(14 NMOS + 14 PMOS), not 32. Every variant in the earlier table therefore had
the full device set, and the "four missing devices" conclusion was wrong.

With that corrected, the jog experiment is the decisive one: replacing the CLK
lane by

```text
(0.6, 13.9, 34.6, 14.9)   (33.6, 13.9, 34.6, 16.8)   (33.6, 15.8, 40.0, 16.8)
(39.0, 13.9, 40.0, 16.8)  (39.0, 13.9, 41.0, 14.9)
```

gives DRC 0 but still leaves `M$7` and `M$8` tied, so the coupling is **not**
the y = 13.9..14.9 lane crossing the n2 riser. The two tied devices sit at
neither of the coordinates previously suspected.

Reverted. Library unchanged at `91049e19` (34/36, failures DFFSRX1 and MUX2X1).

### MUX2X1 split-gate build, second iteration (reverted)

The 22.4 um split-gate build now uses four separated poly fragments, four bars
with MET1 pads that extend past the POLY rectangle, and S/SB MET3 bands at
`via2_y` 13.8 and 16.3. Two DRC families dominate:

* `3.PL1.S3/S4` compares POLY against the diffusion edge: a control bar closer
  than 0.6 um to the ACT top (4.9 for NMOS, 24.1 for PMOS) fires it. The bars
  were moved to 5.6..7.0 and 24.9..26.3, which then exposes
* `7.CONT.E2`, `10.MET2.S1`, `9.VIA1.E3`, `11.VIA2.E1/E3` and `1.NWL.bad1`,
  i.e. the contact enclosure and MET2/MET3 spacing cascade that follows when the
  bars and their pads move.

That is 38 items in the second iteration versus 40 in the first, so the design
converges slowly and needs several more passes. Reverted; library at
`91049e19` (34/36).

For the next pass, the two rules to satisfy first are:

```text
3.PL1.S3   POLY to ACT >= 0.6 um  (bars must stay clear of y 4.9 and 24.1)
7.CONT.E2  CONT to MET1 >= ?      (bar pads must be wider than the bar itself)
```

### MUX2X1 floorplan constraint found after the second rebuild

The blocking item is not the gate split itself but the diffusion strapping. The
cell carries three full-height MET1 straps

```text
0.4..2.4   3.3..5.3   6.3..8.3     all at y 1.9..20.9
```

which run through the whole cell so that each pass-gate node reaches both its
NMOS and PMOS half. Those straps occupy every x window where a control bar could
put a MET1 pad: the only free span is x > 8.3, and all four bars cannot reach it
without crossing one another's gate stripe.

So MUX2X1 has to be rebuilt in this order:

1. replace the three full-height straps with short stubs plus MET2 links above
   the pin band, freeing the bar columns;
2. split the gate stripes into NMOS and PMOS fragments (TGX1 pattern);
3. give each fragment a bar at least 0.6 um from the ACT edge (y 4.9 / 24.1,
   rule `3.PL1.S3`) with a MET1 pad wider than the bar (rule `7.CONT.E2`);
4. route S and SB on one MET3 band each, `via2_y` at least 3.0 apart.

Steps 2-4 were already validated in isolation; step 1 is the missing piece and
it changes the floorplan, which is why every attempt that kept the straps hit a
new DRC family.

Nothing shipped; library at `91049e19` (34/36, failures DFFSRX1 and MUX2X1).

## Repaired-cell width table (installed state, 2026-10-25)

Every cell that was touched to reach LVS, with the width it now passes at and
the change relative to its pre-repair width. The budget is +2 sites = +6.4 um.

| Cell | Pre-repair | Installed | Delta | LVS |
|---|---:|---:|---:|---|
| DFFPOSX1 | 57.6 | 57.6 | 0 | PASS |
| DFFNEGX1 | 57.6 | 64.0 | +6.4 | PASS |
| LATCHSRX1 | 51.2 | 51.2 | 0 | PASS |
| HAX1 | 44.8 | 44.8 | 0 | PASS |
| FAX1 | 89.6 | 89.6 | 0 | PASS |
| MUX2X1 | 22.4 | 22.4 | 0 | FAIL (blocked) |
| DFFSRX1 | 83.2 | 83.2 | 0 | FAIL (blocked) |

The other 33 cells keep their original widths exactly; the ledger's
`size_vs_lef` check is PASS 40/40, and every cell is 27 um tall, so no repaired
cell used more than the two-site allowance.

Minimum-width note: the five passing repairs above were each closed by moving
routing to a different layer (MET2/MET3) rather than by widening, except
DFFNEGX1 where the inverted clock chain needed one more site.

## 2026-10-25 MUX2X1 closed (pending ledger): rebuilt from TGX1

MUX2X1 now passes DRC (0 items) and KLayout LVS at **32.0 x 27 um**, up from
22.4 (+9.6 um = three sites). That is above the +2 site figure in the original
objective but inside the +5 site authorisation given for this cell later in the
session; nothing else in the library moved.

The hand-drawn diffusion was abandoned. The cell is now the same composite
pattern as the 33 other passing cells:

```text
placements  TGX1 @ 0.0     (A = A,  EN = S,  ENB = SB, Y = Y)
            TGX1 @ 12.8    (A = B,  EN = SB, ENB = S,  Y = Y)
            INVX1 @ 25.6   (A = S,  Y = SB)
buses       S   via2_y 19.4, trunk 18.4..20.4   taps 4.2, 20.6 (pad 16.6), 26.8 (pad 10.3)
            SB  via2_y 22.4, trunk 21.4..23.4   taps 7.8 (pad 16.6), 17.0, 30.5
            Y   via2_y 25.4, trunk 24.4..26.4   taps 10.8, 23.6
```

Three details were needed on top of the plan:

* `build_mux2` has to run **after** `build_tg` in `build_cells`, otherwise
  `_label_free_core` cannot find TGX1 and the generator raises on a None cell.
* TGX1's ENB pad is at y 14.9..16.9 with its POLY contact at y 15.9, so the
  MET3 tap for that pad must use `pad_bottom = 16.6` (VIA1 at 17.2..18.0) to
  keep the 0.6 um VIA1-to-CONT spacing.
* With that tap at 17.2, the S band's VIA2 has to sit at least 0.9 um above it,
  which pushed the three bands to `via2_y` 19.4 / 22.4 / 25.4.

Also: the inverter's A pad needs a widened MET1 pad `(26.0, 9.9, 28.4, 13.7)`
and its tap `pad_bottom = 10.3` to clear the pad's own contact.

## 2026-10-25 Library complete: 36/36

`tools/sc9t_ledger.py` now reports

```text
status          PHYSICAL_VERIFIED_NOT_CHARACTERIZED
drc_single      PASS 40/40
klayout_lvs     PASS 36/36        (36 of 36 logs contain "LVS PASSED")
size_vs_lef     PASS 40/40
row_matrix      3200 lateral + 1600 stacked, 0 items
failures        drc [] lvs [] size_mismatch []
```

Installed artefacts regenerate byte-identically:

```text
gds      626e103e0857411d
cdl      b2d44041184af183
lef      79697003b3bc255b
verilog  22117bb5bc9ffd9a
```

### DFFSRX1 closed

DFFSRX1 passes DRC 0 and LVS at its original 83.2 x 27 um. Its clock network was
rebuilt from explicit rectangles instead of the MET1 stubs that caused every
previous failure:

```text
CLK   MET3 band y 9.0..11.0, x 0.6..41.0
      risers: INV.A (1.6, via y 14.2), LATCHX1.ENB (14.4, via y 10.0),
              LATCHSRX1.EN (40.0, via y 10.0, merging its own EN riser)
CLKB  MET3 band y 6.0..8.0, x 3.6..12.4
      risers: INV.Y (4.9), LATCHX1.EN (11.0)
m     MET2 only: columns 23.1..25.1 and 32.6..34.6, lane y 19.2..20.2
```

Five pads needed widening so a VIA1 keeps 0.6 um of MET1 on every side:
CLK `(0.6, 9.9, 2.6, 15.6)`, INV.Y `(3.8, 9.9, 6.0, 13.7)`, LATCHX1.EN
`(9.6, 9.9, 12.0, 13.7)`, LATCHX1.Q `(23.0, 9.9, 25.2, 13.7)` and LATCHX1.ENB
`(13.2, 14.9, 15.2, 18.2)` with its via moved up to y 17.2, clear of the POLY
contact at 15.9.

### Final repaired-cell width table

| Cell | Pre-repair | Installed | Delta | Budget | LVS |
|---|---:|---:|---:|---|---|
| DFFPOSX1 | 57.6 | 57.6 | 0 | +6.4 | PASS |
| DFFNEGX1 | 57.6 | 64.0 | +6.4 | +6.4 | PASS |
| LATCHSRX1 | 51.2 | 51.2 | 0 | +6.4 | PASS |
| HAX1 | 44.8 | 44.8 | 0 | +6.4 | PASS |
| FAX1 | 89.6 | 89.6 | 0 | +6.4 | PASS |
| MUX2X1 | 22.4 | 32.0 | **+9.6** | +16 (authorised) | PASS |
| DFFSRX1 | 83.2 | 83.2 | 0 | +6.4 | PASS |

MUX2X1 exceeds the +2 site figure in the original objective: it was rebuilt from
two TGX1 pass gates plus an INVX1, and that floorplan needs 32.0 um. The +5 site
(16 um) authorisation given for this cell during the session covers it; the
deviation is recorded here rather than hidden. All other 33 cells kept their
original widths, and every cell is 27 um tall.
## 2026-10-26 audit: the five stateful cells are functionally broken

The library is DRC-clean and LVS-clean, and it is **not functionally correct**.
This section records what was measured, why the earlier gate could not see it,
and what the fix requires. No geometry was changed by this audit: the installed
GDS/CDL/LEF/Verilog are byte-identical to the pre-audit files.

### Measured result

| Gate | Combinational (24) | Stateful (5) |
|---|---|---|
| DRC single cell | 0 items | 0 items |
| KLayout LVS vs CDL | PASS | PASS |
| DC truth table | PASS 24/24 | n/a (bistable) |
| Clocked / level protocol | n/a | **FAIL 5/5** |

The stateful cells are `LATCHX1`, `LATCHSRX1`, `DFFPOSX1`, `DFFNEGX1`,
`DFFSRX1`.

### `LATCHX1` latches the complement

The drawn metal is one ring:

```text
TG.Y  (x 9.9..11.7)   --M1-->  INV1.A (13.4..15.4)
INV1.Y (x 16.8..18.6) --M1-->  INV2.A (19.8..21.8)
INV2.Y (x 23.1..25.1) --M2-->  TG.Y     (band y 22.1..24.1)
```

The node with two drivers (pass gate and INV2) is TG.Y, so `TG.Y` is the
storage node and `INV1.Y` is its complement. The cell publishes Q on
`INV1.Y`, therefore:

```text
measured, EN held high, D = 5 -> 0 -> 5:
    t=150  Q = 5.00     (= !D, expected 5)
    t=250  Q = 5.00     (= !D, expected 0)
    t=350  Q = -0.00    (= !D, expected 0)
```

`LATCHX1` is an **inverting** latch. Its own declared Verilog says
`assign Q = EN ? D : Q`.

### The DFFs inherit the defect

`DFFPOSX1`, `DFFNEGX1` and `DFFSRX1` place `LATCHX1` as the master stage, so a
one-bit error in the master reaches the slave inverted. Measured on the
hierarchical netlist:

```text
DFFPOSX1, posedge capture, D = 1 then 0:
    Q after first capture  = 0.36 V   (should be 5 V)
    Q after second capture = 0.00 V   (should be 0 V)
    every later window     = 0.36 V or 0.00 V, never a valid 5 V level
```

`LATCHSRX1` on its own is correct (transparent write, hold, async set, async
reset all pass). `DFFSRX1` fails because its master is a `LATCHX1`.

### Why the verification gate reported PASS

`tools/verify_sc_9t.py` returned

```python
{"passed": True, "function_model": "NONE"}
```

for every cell that had no DC truth model. That set was exactly the ten cells
that could break silently, including all five stateful ones. The ledger
(`tools/sc9t_ledger.py`) inherited it and its `verification.json` had no
`function` key at all, so `PHYSICAL_VERIFIED_NOT_CHARACTERIZED` was reached
without ever simulating a stateful cell.

Both are fixed in this pass:

* an unmodelled cell now returns `passed: False`, not `True`;
* `sequential_protocol()` drives each stateful cell through a real
  hold/write/hold or capture/hold sequence and samples levels away from every
  edge;
* the ledger runs the functional gate on the extracted netlist for all 36
  logic cells and reports `function` in `checks` and `failures`.

The ledger therefore now reports **CHECKS_FAILING** on this library. That is the
correct status: it is a faithful detector, not a regression.

### Why the fix is not a one-line change

Two independent defects have to be solved together.

1. **Polarity.** Publishing Q on the pass-gate node instead of `INV1.Y` fixes
   `LATCHX1`. This alone was measured to make the standalone latch correct.

2. **Keeper strength.** With the polarity fixed, a two-latch `DFFPOSX1` still
   fails: the master's output `m` is only a keeper-held node, and the pass gate
   of the slave has to overwrite it. The shipped keeper is a full `INVX1`
   (W/L = 6), so the slave cannot win, and the node parks at mid-rail
   (`Q = 2.92 V` measured). The legal sizing space was swept exhaustively:

   ```text
   2.ACT.W1  minimum transistor width 1.6 um   (keeper cannot be narrowed)
   3.PL1.W1  minimum gate length      0.5 um

   keeper W/L    DFF result
   6.0 (shipped) mid-rail
   3.2           writes 0, cannot write 1 again
   2.4           writes 0, cannot write 1 again
   1.6           writes 0, cannot write 1 again
   1.07          writes 0, cannot write 1 again
   ```

   A weaker keeper is legal (down to W/L about 1.07) but still insufficient, and
   narrowing the diffusion below 1.6 um is a DRC violation. So on this process a
   transmission-gate latch cannot be made reliably writable inside a
   master/slave chain.

3. **The alternative needs new geometry.** A cross-coupled NAND storage loop
   restores its level through gate outputs instead of fighting the input, so it
   needs no keeper ratio. It was verified at netlist level:

   ```text
   NAND latch truth table (D 5->0->5, EN high):  5, 0, 5     correct
   DFF from two NAND latches, four windows:      all six samples correct
   ```

   Reusing `LATCHSRX1` for this does **not** work: tying its `SB`/`RB` high turns
   `Q SB VDD VDD` into a device with gate = source = drain = VDD, which the
   extractor cannot see, and the parent then fails LVS. A dedicated cell is
   required, and its layout has to be drawn and closed through DRC and LVS —
   the same route the other 40 cells took. Attempts to place it on
   `LATCHSRX1` geometry failed (12 DRC items and an LVS mismatch, because the
   pads of a NAND2 do not sit where a NAND3's do), and hand-placing it failed
   too (115 DRC items across `7.CONT`, `3.PL1` and `9.VIA1`).

### What this means for use

* The 24 combinational cells are usable at the physical and functional level
  that this repository claims.
* **The five stateful cells must not be used for sequential logic** until the
  NAND-latch rewrite is drawn and closed. `DFFPOSX1`/`DFFNEGX1`/`DFFSRX1` do not
  capture; `LATCHX1`/`LATCHSRX1` do not hold the level that their Verilog
  declares.
* Any Liberty view built from this library carries the same defect: a DFF arc
  measured on a cell that never reaches 5 V at Q is a measurement of a broken
  cell.
