# ETRI050_gen_sc_9t

Generated 9T (27 um) standard-cell prototype for the NSPL 0.5 um 2P3M 5 V
ETRI050 process. This is an experimental library, not a released or signoff
library.

- Row height: 27 um (9T); site width: 3.2 um.
- Candidate inventory: 37 logic cells (34 vendor-named cells: 30 combinational
  and 4 storage, plus TGX1, LATCHSRX1 and LATCHNAND1 helpers) and FILLX1-4.
- Canonical delivery target: `/grid/ETRI050/libs.ref/ETRI050_gen_sc_9t`.
  Immutable full-library backups beside it are
  `ETRI050_gen_sc_9t_backup_20261026_preopt` and
  `ETRI050_gen_sc_9t_backup_20261026_prestorage`; both retain their original bytes.
- Current status and qualification boundaries are in `doc/STATUS.md`.
  `verification.json` is the executed physical/function ledger; the complete
  final evidence lives under `/grid/ETRI050/audit/sc9t_storage_native_20261028`.
  Generation-time manifest status is not an acceptance claim.
- Current disposition: **qualified for experimental installation**, not
  signoff release. All 72 nominal cases, 144 load observations and all six
  cross-integrator/step comparisons pass unchanged gates; so do 66 loaded
  environmental observations and five no-external-load SR checks.
  The final audit's installation receipt records the actual canonical cutover.

## Measured area budgets

The common-logic budget is one instance of each of 30 combinational and four
storage cells. The baseline is the installed library immediately before this
native-storage change, not the older pre-combinational-optimization version.
Footprints are measured from rectangular GDS prBoundary geometry:

| Group | Cells | Prestorage 9T (um2) | Native-storage 9T (um2) | Vendor 12T (um2) |
|---|---:|---:|---:|---:|
| Common logic | 34 | 24,019.2 | 21,168.0 | 22,464.0 |
| Combinational | 30 | 15,638.4 | 15,638.4 | 17,049.6 |
| Storage | 4 | 8,380.8 | 5,529.6 | 5,414.4 |

The common total decreases 11.87% from the prestorage library and is 5.77%
below the vendor 12T catalogue total. Storage alone remains 2.13% above 12T:
the generated LATCHX1 has independent EN/ENB hold semantics, unlike the
single-enable vendor latch. These are catalogue footprints, not equivalent
drive strength, a global area optimum, or powered/timed block PPA.
The prestorage DFFSR also has the recorded asynchronous-release defect;
its area is a historical baseline, not acceptance-equivalent functionality.

## Native storage cells

Here 9T denotes routing-track height, not MOS count. All cells remain 27 um
tall; the public pin sets are unchanged.

| Cell | Prestorage width (um) | Native width (um) | Native MOS |
|---|---:|---:|---:|
| DFFPOSX1 | 76.8 | 44.8 | 18 |
| DFFNEGX1 | 76.8 | 44.8 | 18 |
| DFFSRX1 | 99.2 | 70.4 | 26 |
| LATCHX1 | 57.6 | 44.8 | 16 |
| LATCHNAND1 | 35.2 | 28.8 | 10 |
| LATCHSRX1 | 57.6 | 41.6 | 14 |

- Ordinary DFFs share diffusion across two 8-MOS inverting transmission-gate
  stages and use one shared 2-MOS clock inverter.
- LATCHNAND1 keeps its historical public name but now uses an 8-MOS
  noninverting static transmission-gate core plus an enable inverter.
  LATCHX1 adds a static EN/ENB decoder: only EN=1, ENB=0 is transparent;
  00/01/11 retain either stored bit.
- The SR helper uses one 12-MOS noninverting NAND/TG core and an enable
  inverter. DFFSRX1 uses two such cores and one shared clock inverter.
  Active-low set has priority over reset. Both stages are clamped, and
  release without a new effective clock edge retains the forced state even
  with opposite D. Ordered and simultaneous releases are exercised.
- Feedback is switched complementary static feedback, not an always-on
  ratioed keeper. The old minimum-width-keeper experiment does not establish
  that transmission-gate storage is impossible.
- SR reset routing stays at or below y=26.4 um. Mirrored stacked rows leave
  a 1.2 um MET2 seam gap against the canonical 1.0 um narrow-spacing rule.
  The earlier y=26.6 um route failed four MX pair checks and was not published.

The preceding combinational optimizations remain unchanged: native AOI22,
shared XNOR/HA/FA parity, and real TG/MUX/pass-switch layouts. The full-adder
carry remains `CO = A * ~P + C * P`, where `P = A xor B`; extracted checks
cover both SUM and CO rather than only SUM.

## Physical, functional and routing evidence

The current GDS SHA-256 is
`3d0ce3ec3840f47064b72b723ad8824e9403475ddeb821ee9493848dc5f52272`.
All views are generated together and tied to that artifact by the final
source/model/view inventory. Use the actual reports, not historical totals:

- `verification.json`: whole-library canonical DRC/ANT, KLayout LVS,
  extracted function, LEF geometry, true-MY lateral/MX stacked rows and filled gaps.
- `full_verifier_corrected/summary.json` under the final audit: independent
  Magic/Netgen, actual capacitance-PEX function/timing, generated RTL and
  OpenROAD LEF import.
- `electrical_guard20_space_recovered/summary.json`: all-six storage solver/step/slew
  qualification at nominal 5 V/25 C, with both 20/100 fF loads. Both bits
  require continuous rail retention for at least 20 us after the last real
  input/control transition settles; endpoints alone do not establish retention.
  Current, charge, energy and timestep checks are separate requirements.
  Environmental function diagnostics use 20 fF: the nominal model at
  4.5/5.0 V x 0/25/85 C and TT/SS/FF/SF/FS at 5 V/25 C, with extra DFFSR
  no-external-load release checks. These are not a complete process x voltage
  x temperature factorial or a 20 us retention matrix at every environment.
- `characterization/`: new intrinsic research-view measurements and the
  structural/actual-reader audit, not reused old Liberty tables.

The original `full_verifier/`, stopped `electrical/`, failed
`electrical_corrected/` matrix and disk-interrupted `electrical_guard20/`
remain historical failed/incomplete evidence, not current passes.
The earlier measurement-protocol repairs leave cell/model geometry unchanged:
isolation is sampled against the unchanged 100 kohm opposite-data bias after
200 ns, and redundant constant terminal PWL knots are omitted to avoid a
spurious ngspice stop-time breakpoint. Enable/disable timing is a separately
measured biased-load diagnostic, not an intrinsic or formal Liberty arc.
The final numerical repair uses post-run vector extrema instead of circuit
sense elements, 16 collinear segments per unchanged input ramp and geometric
same-valued post-edge knots within the existing 20 ns observation margin.
No tolerances, global 200/50 ps maximum steps, rail/retention windows or
acceptance limits are relaxed. Maximum cross-integrator/step initialized
energy and quiet-current differences are 0.709% and 2.842% against 5% gates.
Node and MOS-bias extrema cover one full-duration fast/default-trap/coarse
run per cell and both loads; external current/KCL/energy cover all cases.

Spack Xyce 7.10 diagnostics are retained separately. Up to 15.60% DC mismatch,
ignored nonzero model parameters and one instantaneous-KCL failure preclude
backend equivalence or numerical-golden claims. Its ngspice transient
references are from the pre-repair matrix, not the current passing run.

The paired `routing_prestorage/` and `routing_native/` audits use the same
current metal-only technology LEF, engine/settings, 74 logic instances,
512 x 270 um core and pre-fill connectivity graph
`4951c5154b7610ccd9182f4decd7ffbd3477ed1f125804a802416dfbe394d654`.
Every signal has a load; native fillers tile the rows. Macro geometry XOR
and canonical DRC/ANT of the routed native streamout are required in addition
to detailed-route success. `doc/STATUS.md` records the observed paired metrics
and any regressions. Logic area/utilization exclude fillers.

This is signal-only placement/pin-access/routing evidence. It does not close
PDN, CTS/STA, calibrated extracted timing, powered block PPA or vendor signoff.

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
- `doc/STATUS.md` - current status and open qualification items

Historical per-cell reports, superseded geometry and planning records remain
in the immutable prestorage/preopt backups. They are not current acceptance
evidence for this GDS.

## Open qualification

- The fresh Liberty view is a partial intrinsic research view. It does not
  qualify full sequential mapping, setup/hold/recovery/removal, calibrated
  PVT timing, power or vendor signoff.
- Official MOS corner files are exercised diagnostically with nominal
  extracted R/C held fixed. Vendor temperature calibration, R/C temperature
  coefficients and absolute process bias/stress limits are not established.
  Measured overshoot is reported; it is not declared safe.
- A real 18T logic cell, powered/timed 12T-vs-9T block PPA, and Calibre/Assura
  signoff remain outside this experimental delivery.
- Cell names collide with vendor 12T names; use a namespace or `_9T` suffix
  when importing both libraries.
- Vendor 12T data licensing remains unresolved.

