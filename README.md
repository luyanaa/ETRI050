# ETRI 0.5um NSPL Open PDK

Open-source, KLayout-centric PDK for the ETRI 0.5um Analog CMOS 2P3M 5V
(NSPL) process. The golden references are the vendor Calibre and Assura
decks retained under `libs.tech/calibre` and `libs.tech/assura`.

## Contents

| Path | Purpose |
|---|---|
| `libs.tech/klayout/etri_05um_converted_final.drc` | KLayout DRC, 164/166 Calibre rules plus conservative forms of `15.CAP.bad4` and `19.IO.W1` |
| `libs.tech/klayout/etri_05um.lvs` | KLayout LVS for MOS/passives and source-verified standalone P/N diodes; BJT remains unvalidated |
| `libs.tech/klayout/etri_05um_ant.drc` | KLayout antenna checks (conservative no-diode form) |
| `libs.tech/klayout/etri_05um_lvl.py` | Layer-versus-layer XOR comparison |
| `libs.tech/magic/SCN3ME_SUBM.10.ETRI.tech` | Magic tech: DRC, LVS, RC extraction rules |
| `libs.tech/magic/run_pex.sh` | Magic RC PEX runner (capacitance/coupling in batch) |
| `libs.tech/xschem/` | xschem symbols and `xschemrc` |
| `libs.tech/models/05cmos_model_260210.lib` | Official model set: `nmos4`, `pmos4`, `pdiode`, `ndiode`, `pnp10`, `p2res`, `pipcap_i` |
| `libs.tech/models/05cmos_model_241213.scs` | Spectre version |
| `libs.tech/models/05cmos_model_240201.lib` | Legacy model, kept for history only (`nfet`/`pfet`) |
| `libs.ref/ETRI050_gen_sc_9t` | Experimental 9T (27 um) standard-cell library; 37 logic cells and 4 physical fillers |

The canonical delivery root is `/grid/ETRI050`, with reference views under
`libs.ref/` and process integration under `libs.tech/`. Run the commands below
from that root. Former OpenRAM-tree paths are historical input/audit locations,
not delivery targets; no `tech/` compatibility alias is installed here.
The canonical KLayout LVS deck is `libs.tech/klayout/etri_05um.lvs`.

## LEF and Liberty characterization (research only)

The physical-view and characterization tools have separate evidence scopes.
`tools/audit_lef.py` checks every pin rectangle on its declared routing layer
against the GDS, including multiple rectangles per layer and multiline LEF
geometry. `gen_sc_9t.py` publishes actual connected MET1/MET2/MET3 conductors
and reciprocal cut-layer keepouts rather than clipped access windows.

```sh
nix-shell ~/librelane/shell.nix --run \
  'python3 tools/audit_lef.py --output audit/lef_current/lef_audit.md'
```

`tools/char_spice.py` measures the intended CDL circuits using
`libs.tech/models/05cmos_model_260210.lib`: sensitized combinational input arcs
at two slews and three loads, fixed-bias input charge, and measured CLK/EN
output arcs. HA/FA outputs are measured separately. Sequential setup/hold,
corners and extracted interconnect are not characterized.

```sh
nix-shell ~/librelane/shell.nix --run 'bash tools/rebuild_liberty.sh'
```

The wrapper creates a fresh timestamped evidence directory, runs delay/Cin/
sequential modes, audits the view and exercises the actual OpenROAD Liberty
parser. It refuses an existing directory and does not merge prior topology
points. Small SPICE decks set 25 C and one thread each, parallelized by `--jobs`.
The native-library measurements are retained under
`audit/sc9t_storage_native_20261028/characterization/`; observed table/cell counts
and reader results are recorded in the library's `doc/STATUS.md`.

The generated Liberty view is **research-only**. These model/extraction
diagnostics do not establish a formal timing-library contract. The filename
carries `_research` and the header states the restriction; it must not be
shipped or quoted as an ETRI guarantee. It provides traceable intrinsic delay
estimates from retained decks, exact model inputs and ngspice logs, not complete
sequential mapping, setup/hold/recovery/removal, calibrated PVT timing or STA.
The full-swing input ramps are 0.1/0.5 ns; the declared 10%-90% Liberty
transition indices are 0.08/0.40 ns.

## Requirements

- KLayout >= 0.30 with the `klayout.db` Python module
- Magic >= 8.3
- xschem >= 3.4
- Python 3
- ngspice for the model smoke regression
- Xyce is optional; use the explicit Spack executable when multiple builds are installed

On this workstation the GUI/back-end tools are available from the librelane
nix-shell:

```sh
cd ~/librelane
nix-shell shell.nix --run 'klayout -v; magic -dnull -noconsole -c "puts [magic::version]"'
```

The `klayout.db` Python module is available inside that nix-shell, not from the
host Python installation. Run `tools/oa_to_gds.py`, `tools/assemble_mpw.py`,
and `tools/check_mpw_top.py` there when they need to read or write GDS.

## MPW assembly and top-level preflight

The repository includes authorized GDS references under `libs.ref/ETRI050/`;
it does not include proprietary Cadence OA views. Any foaHandler-derived
geometry is currently diagnostic only: its installed output is ASCII GDS-style
text, omits child instances, and has no independently validated ETRI
stream-layer mapping. The supported converter therefore rejects that output
rather than installing a misleading GDS fixture. Do not use OA output for
assembly, extraction, or signoff until an independently verified binary stream
conversion and complete geometry are available.

Assemble explicitly placed, authorized binary GDS cores with:

```sh
python3 tools/assemble_mpw.py \
  --output build/mpw_top.gds --top MPW_TOP \
  --core CORE_A=build/core_a.gds:1000:1000:0 \
  --frame libs.ref/ETRI050/MPW_PAD_28pin.gds \
  --check --force
```

Coordinates are in microns. The tool preserves imported GDS cell hierarchy,
rejects cell-name collisions and 12T paths by default, and writes a deterministic
`*.manifest.json`.

Run the explicit top-level evidence checker with a manifest:

```sh
python3 tools/check_mpw_top.py \
  --gds build/mpw_top.gds \
  --manifest tools/mpw_top_manifest.example.json
```

The checker validates the requested top, declared frame/pad/seal-ring/via-array
cells or source GDS references, top geometry, and only explicitly declared
seal-ring/keep-out geometry. A passing reference smoke does not imply a complete
seal ring, pad net assignment, ESD intent, or vendor signoff. See
`tools/README.md` and `ACCEPTANCE.md` for the evidence contract.

## Generated 9T standard-cell prototype

`libs.ref/ETRI050_gen_sc_9t` is experimental, not a signoff-released library.
It contains 34 vendor-named logic cells, TGX1/LATCHSRX1/LATCHNAND1 helpers
and FILLX1-4. Height is 27 um; site width is 3.2 um. Both complete backups
`ETRI050_gen_sc_9t_backup_20261026_preopt` and
`ETRI050_gen_sc_9t_backup_20261026_prestorage` remain immutable under `libs.ref`.

The native-storage candidate preserves public pins and independent
EN/ENB hold semantics. Ordinary DFFPOS/DFFNEG use 18 MOS at 44.8 um width;
DFFSR uses 26 MOS at 70.4 um and clamps both master/slave stages during
asynchronous controls. Dual-enable, single-enable and SR latches use
16/10/14 MOS at 44.8/28.8/41.6 um. Static complementary TG feedback replaces
the obsolete NAND-loop composition; no always-on ratioed keeper is added.
Active-low set priority and ordered/simultaneous release hold are exercised.

Catalogue footprints are one instance per cell, not placed-design PPA or
equal-drive timing:

| Group | Cells | Vendor 12T (um2) | Prestorage 9T (um2) | Native 9T (um2) |
|---|---:|---:|---:|---:|
| Combinational | 30 | 17,049.6 | 15,638.4 | 15,638.4 |
| Storage | 4 | 5,414.4 | 8,380.8 | 5,529.6 |
| Common logic | 34 | 22,464.0 | 24,019.2 | 21,168.0 |

Common area drops 11.87% from prestorage and is 5.77% below the 12T
catalogue. Storage alone is still 2.13% above 12T; the generated latch has
independent EN/ENB semantics, unlike the single-enable vendor latch.
The prestorage DFFSR baseline also has the documented release-hold defect.
These caveats prevent claiming electrical equivalence or a global optimum.

`verification.json` is the executed physical/function ledger. The final
audits under `audit/sc9t_storage_native_20261028/` retain whole-library
DRC/ANT/LVS/function/LEF and row/fill-gap evidence, independent Magic/Netgen,
capacitance-PEX function/timing, actual RTL/LEF readers, continuous-retention
solver/step/slew and official-corner diagnostics, fresh research Liberty,
and paired same-tech routing. Generation-time manifest status is not a pass.
See `libs.ref/ETRI050_gen_sc_9t/doc/STATUS.md` for current results and limits.

The native library passes the experimental upgrade gate. The completed
`electrical_guard20_space_recovered/summary.json` records all 72 nominal
cases, 144 load observations and all six cross-integrator/step comparisons
passing, plus 66 loaded and five no-external-load environmental checks.
Maximum initialized-energy and quiet-current relative differences are
0.709% and 2.842%, below the unchanged 5% gates. The installation receipt
records the canonical cutover and preserved backups.

The initial `electrical_corrected/` matrix remains a failed historical run.
The repair removes circuit-intrusive bias observers and resolves the same
PWL waveform locally: 16 collinear ramp segments and geometric flat-state
breakpoints within the existing 20 ns observation margin. Circuit geometry,
models, tolerances, 200/50 ps maximum steps, rails and retention windows are
unchanged; this is not a Gear-only or globally tiny-step rescue.

Spack Xyce 7.10 is a separate diagnostic, not an equivalent backend or
numerical golden: its 32 matched DC points differ by up to 15.60%, it ignores
nonzero model parameters, and one negative-DFF transient misses the
instantaneous KCL gate. Its ngspice transient references predate this repair.

The deterministic routing fixture has 74 fully loaded logic instances and
native fillers. It requires transistor-macro XOR and canonical whole-stream
DRC/ANT in addition to detailed-route success. This is signal-only, not PDN,
CTS/STA, calibrated vendor PEX, powered/timed 12T-vs-9T block PPA or signoff.
The 18T frame remains a geometry-only experiment, not a qualified logic cell.

## DRC

```sh
klayout -b -r libs.tech/klayout/etri_05um_converted_final.drc \
  -rd gdsfile=layout.gds -rd resultsfile=drc.lyrdb
```

`15.CAP.bad4` and `19.IO.W1` are deliberately **conservative**: they may flag
legal geometry, but they cannot pass a layout the Calibre rule would reject.
Exact per-net DFM aggregation for `19.IO.W1` remains an LVS/DFM task.

## LVS

```sh
klayout -b -r libs.tech/klayout/etri_05um.lvs \
  -rd gdsfile=layout.gds -rd reportfile=lvs.lyrdb \
  -rd netlistfile=layout.extracted.spice
```

The exercised official-device regression covers `nmos4`, `pmos4`, `P2RES`,
and standalone `PDIODE`/`NDIODE` leaves from the official GPIO stream.
Both KLayout and Magic pass the 28-case diode acceptance matrix: polarity,
both terminal opens, DIODE/LVSD gates, exact W/L, invalid multiplicity,
physical parallel wiring, isolated duplicate labels, shared/isolated wells,
and transformed heterogeneous geometry. No BJT stream fixture is available;
`PNPBJT`/`NPNBJT` terminal semantics remain unvalidated.
foaHandler OA output is not a substitute for vendor-stream fixtures.
See `tools/README.md` and `audit/regression_2026-10-23.md` for the evidence
and its boundaries.

Official-cell regression (vendor 12T GDS):
- `INVX1`, `NAND2X1`, `AOI22X1`, `DFFPOSX1`, `FAX1`, `MUX2X1`: DRC clean;
- MOS counts match the vendor CDL exactly for all six cells;
- `p2res` extracts 625 ohm with separate terminals.

## Antenna and LVL

```sh
klayout -b -r libs.tech/klayout/etri_05um_ant.drc \
  -rd gdsfile=layout.gds -rd resultsfile=ant.lyrdb

python3 libs.tech/klayout/etri_05um_lvl.py --ref ref.gds --test test.gds --top TOP
```

The antenna deck ignores diode protection (`ANT_03`/`ANT_06`), so it is
equal-or-stricter than the Calibre ANT deck.

## Magic

DRC:

```sh
printf 'tech load %s/libs.tech/magic/SCN3ME_SUBM.10.ETRI.tech -noprompt\ncif istyle "lambda=0.10(ETRI)"\ngds read layout.gds\n::magic::load TOP\ndrc check\ndrc catchup\ndrc count total\nquit\n' "$PWD" | magic -dnull -noconsole
```

LVS / extraction (optional `--circuit reference.spice` for comparison):

```sh
python3 tools/verify_magic_extraction.py \
  --gdsfile layout.gds --topcell TOP --output-dir build/magic-lvs \
  --circuit reference.spice
```

PEX (capacitance + coupling in batch; distributed R via `extresist` in an
interactive Magic session):

```sh
libs.tech/magic/run_pex.sh layout.gds TOP out/
```

The existing `lambda=0.10(ETRI)` **input** style already implements the vendor
layer numbers and context-dependent CONT (31) classification. Electrical pin
text now attaches to poly/M1/M2/M3 using `labels ... port`; it must not attach
to the non-electrical `xp` plane. Port order follows the GDS stream, not
necessarily the vendor CDL order; compare named pins before positional reuse.

Standalone diodes require both DIODE (57) and an interacting LVSD (60).
Magic recognizes the complete junction; fragmented or interior LVSD must not
split it into multiple devices. Ordinary MOS source/drain junctions must not
become extra diodes. The NMOS/NDIODE substrate rules support the default P
substrate (`space/w`); adding PWELL geometry is not a prerequisite.

The wrapper retains a geometry/text-preserving `input_flat.gds` so split
PCell masks and transformed child pin text reach Magic in the same context.
Native `.ext`/`.spice` own the device graph and remain unmodified. A separate
`annotated.spice` adds GDS-measured vendor W/L. `geometry_annotations.json`
retains each unique native location, or every junction in an explicitly
interchangeable equal-W/L parallel group; it never guesses per-instance
locations when the native SPICE terminal signature is identical.

Run inside `~/librelane`'s `nix-shell shell.nix`:

```sh
make verify-devices OUT=build/diode-acceptance
python3 -m unittest discover -s tools -p 'test_*extraction.py' -v
```

W/L tolerance is zero in both engines. The four missing-marker/empty-layout
Magic cases are structural mismatches against a nonempty reference; Netgen
reports `NOT_CHECKED` for them, not PASS. Execution/setup errors remain failures.

The vendor 12T audit uses zero W/L tolerance: 29/34 cells match as raw MOS
graphs on both exercised Magic versions. The other five have gate-order or
split-branch representations documented in `audit/regression_2026-10-23.md`;
independent KLayout extraction agrees with Magic. These are not demonstrated
failures of the vendor's gate-aware LVS rules. Original GDS/CDL are preserved.

These checks establish extraction properties under the vendor diode rules,
not electrical-model equivalence, hierarchy-preserving Magic import, arbitrary
GPIO/BJT correctness, DRC parity, or calibrated parasitic R/C.
OA-derived foaHandler output remains invalid extraction evidence: it is ASCII
GDS-style text, omits child instances, and lacks a validated stream-layer map.

## xschem and SPICE smoke

```sh
export PDK_ROOT=$PWD
export PDK=ETRI050
xschem --rcfile libs.tech/xschem/xschemrc

XYCE=/home/yanlu/spack/opt/spack/linux-ivybridge/xyce-7.10.0-lfrc7zxg3xzdkh67lqrvbig5oyxrklvf/bin/Xyce \
  tools/verify_regression.sh build/regression
```

The regression records ngspice, Xyce, and headless xschem independently as
`PASS`, `NOT_AVAILABLE`, or `FAIL`. Xyce is selected explicitly here because
this Spack installation has two Xyce 7.10.0 builds and an unqualified
`spack load --sh xyce` is ambiguous. The model smoke confirms parser/load and
operating-point execution; it does not claim cross-engine numeric equivalence.

## Known gaps

- Vendor Calibre/Assura signoff is not run by this repository.
- [ ] **TODO — BJT LVS:** obtain trustworthy binary streams of the vendor
  `pnp2/5/10` and `npn2/5/10` PCells, implement KLayout BJT extraction, and
  validate Magic C/B/E ownership and emitter area against the vendor rules.
  Keep BJT outside the diode acceptance result; the available official GPIO
  and PAD streams contain no BJT(56) layer.
- Magic P2RES is not validated: the exercised official leaf emitted no native
  ports or devices. The KLayout 625-ohm result must not be attributed to Magic.
- The MPW reference frame is not a complete assembled submission. The
  preflight checker correctly reports the reference smoke's seal ring as
  optional/not present. A submitted design must provide a closed seal ring,
  via arrays, pad names, keep-outs, and explicit ESD/power intent.
- Magic LVS/DRC does not yet have full parity for vendor special layers and
  official GPIO GDS produces unsupported layer/datatype diagnostics.
- KLayout PEX is intentionally deferred; Magic PEX is diagnostic and vendor
  Calibre PEX remains the signoff authority.
- OA hierarchy preservation is intentionally out of scope. foaHandler output
  must not be treated as a valid binary GDS conversion until its format,
  geometry completeness, and ETRI stream-layer mapping are independently
  validated.
- The 9T library covers 34 vendor-named logic functions, four fillers and three
  helpers. Current dual-engine and numerical evidence is recorded in its
  `doc/STATUS.md`, not inherited from old GDS results. Research Liberty is
  single-corner, not signoff timing or a calibrated substitute for vendor 12T.
  Signal-only routing does not close PDN, timed block PPA or vendor signoff.
- Vendor 12T/GPIO/MPW GDS, CDL, LEF, and LIB redistribution authorization has
  not been recorded. Do not publish those binaries or a 9T layout derived from
  them without a licensing review.
