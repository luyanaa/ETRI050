# LEF and Liberty characterization (research only)

## Status and scope

The characterization flow is a research estimate, not a formal timing library
or a signoff result. The fresh optimized-circuit run is archived under
`audit/sc9t_opt_20261026/characterization_final/`:

| Measured view | Cells | Points / pins |
|---|---:|---:|
| Combinational delay/transition | 29 | 1,464 points |
| Sequential CLK/EN-to-output | 6 | 72 points |
| Input capacitance | 35 | 77 pins |

The emitted partial research Liberty contains 35 cells, 268 timing tables and
77 measured input capacitances. Its structural audit found zero problems;
OpenROAD actually read it and reported 35 library cells. Four fillers and the
two constant tie cells have no measured input timing arcs and are absent.
This parser proof does not establish complete technology mapping or STA:
storage state groups, constraints, power and worst-case coverage are absent.

SPICE decks select the typical (`MOS`) section of
`libs.tech/models/05cmos_model_260210.lib`, use a 5.0 V supply, and instantiate
the cell CDL from `libs.ref/ETRI050_gen_sc_9t/cdl/`. Every deck explicitly
sets `.temp 25`; the generated Liberty labels its nominal condition
typical/TT, 5.0 V and 25 C. This is
intrinsic CDL-based characterization, not Magic/PEX-extracted timing.
There are no SS/FF or temperature sweeps, setup/hold or recovery/removal
constraints, power characterization, or vendor timing guarantees.

The scripts do not import per-width gate-overlap capacitance constants; input
capacitance is measured by the ramp procedure below. The old paragraph that
attributed another process's overlap values to ETRI050 is superseded.

## Manifest and deck construction

`char_spice.py` reads the library CDL and `manifest.json`. CDL `.SUBCKT`
port order controls instance pin ordering; the manifest supplies a required
direction for every port and the Verilog output functions used to sensitize
inputs and identify expected transitions. Missing direction metadata is an
error. Only pins declared `INPUT` and `OUTPUT` are treated as such; supply
pins are excluded from signal stimulus.

For combinational delay, the flow enumerates static assignments of all other
inputs. It evaluates the manifest Boolean function with the toggling input at
0 and 1, then chooses a sensitizing assignment for each output. Outputs that
share an assignment are measured together. This covers both `SUM` and `CO`
where applicable, including HAX1 and FAX1; it does not assume one generic
hold vector works for every cell.

## Combinational delay and transition

Each combinational deck toggles one input at a time. PULSE full-swing ramp
durations are 0.1 ns and 0.5 ns. The declared Liberty 10%-to-90% input
transition indices are therefore 0.08 ns and 0.40 ns, not the full ramps.
Three parallel cell instances carry output loads of 5, 10 and 20 fF.
The transient uses a 5 ps step. Waveform crossings are linearly
interpolated: delay is input 50% to output 50%, and output transition is
10%-to-90% (or 90%-to-10%) of the 5 V swing. The analysis uses the first
crossing of each input polarity and accepts an output event only before the
next input edge, preventing a later or half-cycle transition from being
attached to the wrong event.

## Input capacitance

For each manifest input, the `cin` deck ramps that pin from 0 to 5 V over
1 us through a sense source. It integrates sense current by trapezoidal
integration and reports `Q / 5 V`. Other inputs are held at the static
levels in the code's `CIN_HOLD_HIGH` policy; active-low reset/set-bar pins
`RB`, `SB`, `R` and `S` are held high (deasserted) when not the ramped pin.
This is a ramp-derived whole-pin input measurement, not an overlap-width
estimate.
This fixed-bias capacitance depends on selection state, especially for
pass-gate data pins; it is not a worst-case pin-capacitance characterization.

## Sequential CLK/EN-to-output arcs

The sequential path recognizes a storage cell from its manifest-directed
`D` input and `Q` output, then uses `CLK` when present or `EN` for a
level-sensitive latch. The D stimulus is high before the first active
capture/enable edge. DFFPOSX1 and DFFSRX1 use rising CLK; DFFNEGX1 uses
falling CLK; latch arcs are measured from rising EN. Active-low `RB`/`SB`
and `R`/`S` controls are held high to deassert reset/set.

For each active CLK/EN edge, the analyzer searches for the first Q transition
after that edge and strictly before the next control transition. It measures
the edge-to-output 50% delay and output 10%-to-90% transition at 5, 10 and
20 fF loads. The sequential full-swing control ramp is fixed at 0.1 ns
(0.08 ns between the 10% and 90% thresholds). Inactive-edge
events and transitions in the next half-cycle are not credited to the active
edge. These measurements are not setup/hold, recovery/removal, or
clock-to-output min/max characterization.

## Liberty generation and omissions

`char_liberty.py` uses the LEF `SIZE` for cell area and the CDL-ordered
manifest metadata for pin directions and functions. It emits measured
combinational arcs as 2-slew x 3-load NLDM tables and measured sequential
CLK/EN-to-output arcs as load tables. It does not pad missing data:

- A combinational table is emitted only when its entire 2 x 3 slew/load grid
  is present. Incomplete timing kinds/arcs are omitted.
- A sequential timing kind is emitted only when measurements exist for all
  reported loads. Incomplete sequential tables are omitted.
- Missing input capacitance is marked `UNMEASURED`; it is not replaced with
  `0 fF`. Values above the code's 200 fF filter are dropped rather than
  published.
- High-Z enable/disable timing is not inferred from a Boolean function.
  A three-state function may be described, but an unmeasured loaded
  transition does not become a timing arc.

The generated file uses the `_9t_research` suffix and carries the
non-signoff caveat. It does not contain setup/hold constraints, SS/FF corners,
extracted parasitics, power arcs or signoff characterization.

Delay thresholds are explicitly 50% for input and output; slew thresholds are
10% and 90% for both polarities. The legacy JSON keys `load_f`/`loads_f`
contain numeric fF values, whereas `slew_s` is the full PULSE ramp in seconds
and `cin.json` contains SI farads. The Liberty emitter converts to ns/fF
and the declared transition convention; do not interpret `load_f` as SI F.

## Fresh characterization workflow

Run from the repository root inside the LibreLane nix shell. The wrapper makes
a timestamped evidence directory by default; an explicitly supplied directory
must not already exist. Use fresh evidence after topology or characterization-
input changes; do not merge earlier waveforms into the new result. The final
R4 change only trims implant masks: CDL, both LEFs and manifest cell metadata
are identical to the final measured inputs, as recorded by `mask_delta.json`.
This intrinsic view does not claim those mask-only changes are PEX-neutral.

```sh
nix-shell ~/librelane/shell.nix --run \
  'JOBS=4 bash tools/rebuild_liberty.sh'
```

`tools/rebuild_liberty.sh [new-evidence-directory]` runs `delay`, `cin` and
`seq` modes, writes decks/logs/waveforms and JSON under that evidence
directory, emits
`libs.ref/ETRI050_gen_sc_9t/lib/ETRI050_gen_sc_9t_9t_research.lib`, then runs
`tools/audit_liberty.py` against that Liberty and the cell LEF, then the actual
OpenROAD parser, retaining `liberty_parser.log`. Process failures and missing
or empty waveform output fail the run; an empty measured dataset is rejected.
`JOBS` controls independent ngspice decks (default 4); each uses
`num_threads=1` and `OMP_NUM_THREADS=1` to avoid nested oversubscription.

For a focused manual run, `char_spice.py` accepts `--mode delay|cin|seq`,
`--output DIR`, optional `--cells NAME,...`, `--limit N` and `--jobs N`.
`char_liberty.py` accepts `--input DIR/characterization.json` and
`--output FILE`. Manual runs must also use a fresh directory when geometry or
topology changes: the SPICE runner resumes cached waveforms and merges points
within its output directory.

## Superseded historical coverage (2026-10-25)

The earlier pre-optimization run recorded:

```text
delay sweep        29 cells, 1200 points
input capacitance  34 cells,  74 pins
clock-to-output     3 cells,  10 points
Liberty output     30 cells,  53 timing arcs, 62 pin capacitances
```

These are historical counts only. They predate the optimized geometry and
current physical/function gate; they are not current calibration. The fresh
run and actual parser evidence are identified above. Earlier sample
timing/capacitance values are not carried forward as current data.
