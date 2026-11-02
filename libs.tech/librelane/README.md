# ETRI050 LibreLane support

This directory contains the LibreLane technology integration for the ETRI
0.5 µm 2P3M 5 V process.

## Ported standard-cell library

`libs.ref/ETRI050_fd_sc_12t` contains the vendor 12T views:

- Liberty: TT / 5.0 V / 25 °C (single corner; no SS/FF in the vendor data)
- LEF: cell LEF + technology LEF (`SITE core`, 3.2 × 36 µm, 12T)
- GDS, CDL, Verilog

Source: `_analysis/factory/NSPL_0p5um_Digital_CMOS_2P3M_5V_V1p1_12T_*`.
Vendor-original files are kept as `*.bak`; `*_librelane.*` are the flow views.
Redistribution authorization for vendor 12T/GPIO/MPW GDS, CDL, LEF and LIB is
not recorded in this tree; treat this as a local integration.

## High-density 9T prototype

`libs.ref/ETRI050_gen_sc_9t` is the generated density experiment:

- Row height 27 um (9T), site 3.2 um; the 54 um 18T frame is geometry-only.
- 37 logic cells plus four fillers, with consistent GDS/LEF/CDL/Verilog views.
- Immutable full-library backups are
  `libs.ref/ETRI050_gen_sc_9t_backup_20261026_preopt` and
  `libs.ref/ETRI050_gen_sc_9t_backup_20261026_prestorage`.
- Storage uses native shared-diffusion static transmission-gate stages.
  Ordinary positive/negative DFFs are 44.8 um wide with 18 MOS; independent
  EN/ENB hold and active-low set-priority/release behavior remain explicit.
  No always-on ratioed keeper is added.
- Current budgets, 12T comparison caveats and observed qualification are in
  `libs.ref/ETRI050_gen_sc_9t/doc/STATUS.md`. Catalogue footprints are not
  equal-drive timing or placed-design PPA.
- Current cell/row DRC/ANT and extracted LVS/function evidence comes from
  `verification.json` and `audit/sc9t_storage_native_20261028/`, not old status
  snapshots. The fresh corrected full verifier passes all 41 cells, including
  independent Magic/Netgen and capacitance-PEX function/timing.
- The all-six nominal retention matrix passes 72 cases, 144 load observations
  and all cross-integrator/step comparisons with unchanged limits; 66 loaded
  environmental observations plus five no-load SR checks pass. See
  `electrical_guard20_space_recovered/summary.json` under the final audit.
  These checks use nominal extracted R/C, not calibrated full-PVT signoff.
- Both same-tech signal-only routing fixtures complete with 74 loaded logic
  instances, native fillers, fixed connectivity/core/tracks, detailed-route
  violations zero, macro-geometry XOR identical and canonical whole-stream
  DRC/ANT zero. This is not a PDN or timing result.
- **Liberty is research-only, single-corner and intrinsic-CDL based.** It has
  no setup/hold, extracted interconnect or signoff characterization. The vendor
  12T timing view belongs to the vendor 12T flow; it is not a timing substitute
  for same-named 9T cells.

The signal fixture does not fix the PDN/power-terminal or timed-block blockers
below and does not establish vendor-signoff equivalence.

## Vendor 12T flow status (historical bring-up)

### Working

- PDK loading and `OpenROAD.STAPrePNR`.
- `etri050_smoke` (8-bit synchronous register, 100 ns):
  - pre-PnR setup WNS +97.26 ns, hold +0.85 ns
- `etri050_smoke1` (1-bit synchronous register):
  - full flow to `OpenROAD.STAPostPNR` completed with:
    - setup WNS +97.09 ns
    - hold WNS +1.43 ns
    - detailed routing **0 violations**
  - full-flow invocation used:
    `-S OpenROAD.GeneratePDN -S OpenROAD.CheckAntennas -S Checker.DisconnectedPins`
    while PDN/power-pin integration is being fixed.

### Working fixes

- **Pin access:** the ETRI LEF tracks need symmetric LEF offsets:
  `MET1 X/Y 1.5/3.0`, `MET2 X/Y 1.6/3.2`, `MET3 X/Y 2.0/3.0`.
  Before this, DRT-0073 reported no access points; after this the 1-bit smoke
  routes with 0 violations.
- **Via model:** `*_tech_librelane.lef` adds explicit V12/V23 vias and removes
  the POLY1-based V01 signal via rule.
- **DFFSRX1 blackbox:** `*_blackbox.v` is a declaration-only model. The
  vendor-body blackbox path made Yosys/LibreLane emit an invalid `else if`
  without a preceding `if`. The declaration-only model lets the async-reset
  serializer map 275 `DFFSRX1` cells and pass pre-PnR STA.
- **CTS:** `CTS_MAX_SLEW=1.0`, `CTS_MAX_CAP=1.2` must be set in the design
  config; the vendor Liberty lacks the default slew attribute.
- **Buffer pins:** `SYNTH_DRIVING_CELL=BUFX4/Y`,
  `SYNTH_BUFFER_CELL=BUFX4/A/Y`, tie cells use `/Y`.

### Remaining blockers

- PDN generation is skipped in the working full-flow run. Research results:
  - the default PDN (rails + MET2/MET3 straps) makes `RepairDesignPostGPL`
    fail for every instance;
  - a rails-only `pdn_rails_only.tcl` passes placement and detailed routing,
    but PSM reports no VDD/VSS terminals (2 power-grid violations);
  - adding a single MET2 vertical-strap definition makes placement fail again;
  - a MET3-only stripe (no MET2 strap) passes placement but still has no
    VDD/VSS terminals;
  - adding `-pins MET1` produces 216 PSM violations;
  - an actually empty PDN config crashes OpenROAD in PDNSim
    (`generateTopLayerFillerNodes`).
  Therefore the MET2 vertical strap, not the MET1 rail, is what blocks
  placement/pin access.

  **Least-invasive working configuration:** use
  `pdn_rails_only.tcl` as `PDN_CFG` in the design config.  This keeps
  `OpenROAD.GeneratePDN` in the normal flow, passes placement, CTS, detailed
  routing with 0 violations, and reaches `STAPostPNR`.  It does not yet
  provide top-level VDD/VSS terminals, so `Checker.PowerGridViolations` and
  `Checker.DisconnectedPins` remain skipped.

  Power-checker research: the top VDD/VSS ports are `USE SIGNAL`; adding
  `-pins MET1` yields 216 PSM violations; a core ring or MET3-only stripe
  passes placement but still reports no terminals.  A manual `dbBPin` box on
  a MET1 rail is still reported as an unconnected shape by PSM.  A real
  terminal needs a pin shape tied into the special-net topology (or a
  post-placement ring/pin), not just a BTerm box.
- Top-level VDD/VSS are therefore not connected; the disconnected-pin checker
  is skipped in the bring-up run. This is **not power-signoff clean**.
- The full serializer P&R (275 async-reset flops) reaches post-CTS resizing but
  hits `RSZ-0060 Max buffer count reached` while repairing hold. The serializer
  pre-PnR STA passes; this is a resizer/floorplan tuning issue.
- DRC/LVS signoff is not enabled for ETRI050 in this flow.

## Usage

For the current bring-up flow, set:

```yaml
PDN_CFG: /grid/ETRI050/libs.tech/librelane/pdn_rails_only.tcl
```

and use:

```bash
librelane --manual-pdk --pdk-root /grid \
  -S OpenROAD.CheckAntennas -S Checker.PowerGridViolations \
  -S Checker.DisconnectedPins --to OpenROAD.STAPostPNR ...
```

```bash
export PDK_ROOT=/grid
export PDK=ETRI050
```

Main config: `libs.tech/librelane/ETRI050_fd_sc_12t/config.tcl`.
Per-flow tracks: `libs.tech/librelane/ETRI050_fd_sc_12t/tracks.info`.
Example designs: `libs.tech/librelane/example/etri050_smoke*.sv`.

## Magic / OpenRCX / KLayout observations

- **Magic:** installed and the ETRI tech is present, but direct `def read` of the
  OpenROAD DEF fails on layer/via names: DEF uses `MET1`, `MET2`, `MET3`, `V12`,
  `V23`, while the Magic tech uses `metal1`, `metal2`, `metal3`, `via1`, `via2`.
  Magic also objects to the DEF special-net route syntax.  Magic is usable for
  cell PEX/LVS, not as a direct routed-DEF streamout without a name/route map.
- **OpenRCX:** the tree has ITF/TF data
  (`_analysis/factory/TECH/*.itf`, `*.tf`) but no OpenRCX rules.  The current
  `OpenROAD.RCX` step therefore does not produce a SPEF, and KLayout.StreamOut
  cannot run from the normal flow.
- **KLayout:** both runset files exist and are directly callable:
  `libs.tech/klayout/etri_05um_converted_final.drc` and
  `libs.tech/klayout/etri_05um.lvs`.  The DRC deck ran on a DEF-exported GDS,
  but the DEF/LEF import produced abstract macro geometry (and a
  `macro_layout_files` retry produced 485 markers); this is an import/mapping
  issue, not a claimed DRC result.  The LVS deck needs a reference CDL via
  `-rd circuit=<ref.cdl>` and a matching `-rd topcell`; no design reference
  netlist has been generated yet.

- **Magic cannot generate OpenRCX rules.**  OpenRCX `generate_rules.tcl`
  requires a reference-extractor `patterns.spef`.  Magic emits SPICE/`.ext`,
  not SPEF.  In addition, the ETRI Magic tech maps GDS through Calma layers
  42/43/46/49/51/50/61, while the vendor standard-cell GDS uses layers
  2/11/12/14/15/31/32/235; direct `gds read` reports unknown layer/datatype.
  Magic therefore cannot be used as-is as the OpenRCX reference extractor.

## KLayout runner and current results

`klayout_check.sh <input.def> <topcell> [outdir] [reference.cdl]` performs:

1. KLayout DEF import with the technology LEF, cell LEF, and real
   standard-cell GDS (`macro_layout_files`);
2. DRC with `etri_05um_converted_final.drc`;
3. LVS extraction/compare with `etri_05um.lvs`.

Observed on the routed `etri050_smoke1` DEF:

- GDS export succeeds and preserves the standard-cell hierarchy.
- DRC runs successfully.  A single `INVX1` cell reports 0 markers; the
  routed smoke design reports 485 markers.  The fill cells each report
  `5.NSD.bad1` and `6.PSD.bad1`, so this is a deck/cell-consistency issue rather
  than a missing DRC deck.
- LVS passes on the standalone `INVX1` (`LVS PASSED`).  With `deep` enabled,
  the routed top cell now extracts hierarchical subcircuits and the correct
  top-level pin names (`VDD`, `VSS`, `clk`, `d`, `en`, `q`, `rst_n`) after
  top-level labels are present.  Full-chip compare is still blocked by the
  AOI/OAI symmetry ordering and fill-cell subcircuits, so this deck is not yet
  full-chip signoff.

Cell-level LVS sweep after enabling `deep`:

- `INVX1` PASS
- `DFFPOSX1` PASS
- `BUFX2` PASS
- `AOI21X1` FAIL
- `OAI21X1` FAIL
- `FILLX2/3/4` FAIL

The AOI/OAI failures are symmetry/topology ordering between the vendor CDL and
the extracted layout.  Swapping A/B in the AOI21 reference subcircuit makes the
standalone AOI21 LVS pass, confirming this is an A/B pin-order issue rather
than a layer/connectivity error.  The default compare still does not resolve it
automatically.  The fill cells have no devices, so their reference subcircuits do
not match the extracted nets.  These are cell-level deck gaps, not DEF import
or layer-map failures.

## KLayout via-macro fix

KLayout's DEF reader emitted the LEF `VIA_V12`/`VIA_V23` macros on the LEF
layer ordinals (`9/10/11/12/13`) instead of the ETRI GDS layers.  The runner now
remaps them to `MET1/VIA1/MET2` and `MET2/VIA2/MET3`.  Combined with removing
the top-level LEF abstract device layers, routed DRC drops from 485 to 4
markers; the remaining four are the fill-cell `NSD`/`PSD` context checks.
