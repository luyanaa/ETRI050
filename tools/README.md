# Tools

This directory contains the supported open-PDK conversion, MPW assembly, and regression helpers.

## OpenAccess conversion

`oa_to_gds.py` invokes foaHandler once per `layout.oa` view. The installed
foaHandler 2.0 `-gds` output observed here is ASCII GDS-style text, not binary
GDS; the converter rejects that output before installing it. The output also
contains direct cell paintings only and does not preserve or flatten OA child
instances. No OA-to-ETRI stream layer map has been independently validated:
the source's `layerIdx - 1` expression indexes its OA layer table and does not
establish that the emitted value needs another offset. The current output is
not a valid KLayout/Magic extraction fixture or foundry-signoff stream. Do not
use a global `layer - 1` remap. Obtain Cadence `strmout`, vendor-stream GDS, or
another independently validated map and geometry-complete conversion first.

## MPW utilities

See `../README.md` for `assemble_mpw.py`, `check_mpw_top.py`, and their
manifest contract.

## Regression

`verify_regression.sh` runs the model parser/operating-point smoke, explicitly
selected Xyce smoke, and headless xschem netlisting. It does not replace the
KLayout/Calibre geometry and LVS acceptance evidence recorded in
`../audit/`.

`make verify-devices OUT=build/diode-acceptance` runs both
`verify_device_extraction.py` (KLayout) and `verify_magic_extraction.py`
(Magic/Netgen) on the source-verified diode matrix. Each checks official
source/fixture hashes and non-text geometry XOR before generating negative
and explicitly synthetic aggregate fixtures. `summary.json` and
`fixture_mutations.json` retain every expected and actual outcome.

The Magic command also supports one arbitrary top:

```sh
python3 tools/verify_magic_extraction.py \
  --gdsfile design.gds --topcell TOP --output-dir build/magic-lvs \
  --circuit reference.spice
```

It retains `input_flat.gds`, native `.ext`/`.spice`, `annotated.spice`,
`geometry_annotations.json`, and engine logs. Flattening preserves source
geometry and transformed text; no pin names are used to connect devices.
Only W/L is added to the separate annotated view. Equal-W/L native devices
with the same terminal signature share an explicit geometry group containing
every physical junction; no individual location is guessed. Unequal W/L
under one indistinguishable signature is an error. Netgen execution/setup
failures remain UNKNOWN
and fail acceptance even for expected-negative cases. Empty versus nonempty
device graphs are explicit structural mismatches with `netgen_status=NOT_CHECKED`.

Use `python3 -m unittest discover -s tools -p 'test_*extraction.py' -v`
for durable extraction regressions. BJT implementation is deferred in the
root README's TODO; it is not part of the diode pass.

## 9T / 18T generated cells

The experimental 9T library is generated from code, not from a vendor GDS
copy:

- `gen_sc_9t.py` writes consistent candidate GDS/LEF/CDL/Verilog/manifest.
  The source root supplies the vendor raw technology LEF from
  `libs.ref/ETRI050_fd_sc_12t/lef/ETRI050_fd_sc_12t_tech.lef`;
  generation does not depend on an archived `_analysis/factory` directory.
  Explicit source-root and script paths are canonicalized for symlinked roots.
  LEF pins expose actual connected MET1/MET2/MET3 through real vias.
  Reciprocal CONT/VIA1/VIA2 keepouts preserve the canonical cut spacing;
  non-pin internal conductors are obstructions, not the pin's own metal.
- `sc9t_geometry.py` owns the 27 um frame and geometry-only 54 um frame.
  Every 9T cell and filler uses the 13.7 um NWELL floor; the 18T frame
  spans the union of two mirrored wells, 13.7..40.3 um. Narrow filler gaps
  must not create well notches or channel-implant spacing errors.
  The lowest legal PMOS ACT is 15.1 um (1.4 um well enclosure); channel
  implant enclosure is 0.5 um in y. These are exact-limit invariants, not
  spare room for future device movement.
- `sc9t_combinational.py` implements combinational and pass-switch cells;
  `sc9t_sequential.py` implements native single-height storage geometry.
  The DFFs are single-height, not deferred to 18T.
- `verify_sc_9t.py --library-dir DIR --output-dir NEW_DIR` runs canonical
  DRC/ANT, KLayout/Netgen and independent Magic/Netgen LVS, extracted function,
  capacitance-PEX function/timing, OpenROAD LEF import and generated RTL.
  `--physical-only` omits electrical checks; that is not functional proof.
  Tri-state functional checks use 200 ns plateaus against an opposite-data
  100 kohm bias, retaining the 0.2 ns edges and rail thresholds. Enable/disable
  timing is measured separately for both data levels and all three loads;
  these bias-dependent diagnostics are not intrinsic or formal Liberty arcs.
- `qualify_sc9t_storage.py --library-dir DIR --output-dir NEW_DIR` measures
  actual all-net MagicRC storage circuits; no schematic fallback is accepted.
  Numerical qualification at nominal 5 V/25 C requires all six storage cells,
  both 20/100 fF loads, 0.1/1/10 ns input slews, trap/Gear2 and 200/50 ps
  maximum steps. A partial selection cannot pass the full matrix. Capture samples precede
  latch disable; retention begins only after the final real input/control
  transition has settled. Each bit must remain continuously at its expected
  rail for at least 20 us, with complete time coverage and charge closure.
  Node/MOS-bias extrema, source-current quiet tails and four-field
  net/gross/positive/negative energy are retained independently.
  The default sensitivity selection covers three DFFs; use
  `--sensitivity-cells DFFPOSX1,DFFNEGX1,DFFSRX1,LATCHX1,LATCHNAND1,LATCHSRX1`
  to request all six. Sensitivity uses a 20 fF load: the nominal model at
  4.5/5.0 V x 0/25/85 C, then TT/SS/FF/SF/FS at 5 V/25 C, with extra
  DFFSR no-external-load simultaneous-release checks. This is not a full
  process x voltage x temperature factorial or continuous-retention matrix.
  All sweeps retain nominal R/C; vendor temperature calibration and absolute
  process stress limits are not established. These diagnostics do not qualify
  formal Liberty or vendor PEX.
  Redundant equal-valued terminal PWL knots are omitted only when emitting
  sources: SPICE holds the final value indefinitely. This avoids an observed
  ngspice endpoint-breakpoint abort without changing any real input ramp,
  solver/tolerance/maxstep, protocol endpoint or strict coverage/rail guard.
  Input ramps receive 16 collinear subdivisions and constant-valued post-edge
  knots, starting at 1% of the rise duration and doubling within the protocol's
  20 ns settled-observation margin. Knots are clipped before the next ramp and
  protocol end. These resolve delayed internal stiff-RC responses without
  changing the physical voltage function, global maximum step, tolerance or
  acceptance gate; they are not a globally fixed tiny timestep.
  Internal-node and MOS-bias extrema use post-run accepted-point vector
  reductions, not extra circuit sense elements. Observing biases must not
  change the DUT matrix or its accepted transient trajectory.
- `sc9t_ledger.py --library-dir DIR --output-dir NEW_DIR --write-ledger`
  records executed single-cell DRC/ANT (41), KLayout LVS and extracted
  function (37), 3362 lateral pairs (real MY), 1681 stacked MX pairs and
  328 narrow-filled-gap cases. A nonzero process return, missing report or
  failed check prevents a green ledger. `--jobs` bounds functional workers.
- `audit_sc9t_routing.py` exercises the fixed 74-logic-instance signal
  fixture with native FILLX1-4 and verifies both detailed routing and
  canonical DRC/ANT on the streamed native GDS. It is not a PDN/STA flow.
  Pass the candidate's generated `lef/ETRI050_gen_sc_9t_tech.lef` to
  `--tech-lef`; the raw vendor LEF still contains the nonmetal V01 via rule
  and is not the detailed router's metal-only technology input.
- `rebuild_liberty.sh [NEW_DIR]` runs fresh delay/Cin/sequential measurements,
  the research-view structural audit and the actual OpenROAD Liberty parser.
  It does not produce formal timing, setup/hold, PEX or corner qualification.
- `test_sc9t_mixed_height.py` writes the 18T frame LEF and checks canonical
  DRC beside mirrored 9T frames. No real 18T logic cell is qualified.
- `libs.ref/ETRI050_gen_sc_9t/doc/STATUS.md` is the current evidence and
  qualification boundary; older per-cell reports are historical only.

Run these with the KLayout Python module available (the librelane nix-shell).
Keep candidates in private audit workspaces; do not replace the published
`libs.ref` library until its complete evidence has been reviewed. The scripts
also fall back to KLayout's embedded `pya`; a direct `python3` run on a host
without `klayout.db` will still fail at import.

