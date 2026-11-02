# MPW tapeout acceptance matrix

Scope: analog/mixed-signal MPW use of the ETRI 0.5 µm Analog CMOS 2P3M 5 V NSPL process. The 12T standard-cell library is excluded from this acceptance gate.

A cell or assembled block is **RELEASE** only when every REQUIRED row passes. `INFERENCE` marks a local open-source check that is stricter than, or not equivalent to, the vendor signoff run.

| ID | Area | REQUIRED evidence | Gate |
|---|---|---|---|
| DRC-1 | Geometry | KLayout DRC returns zero errors on the submitted top cell and all reachable hierarchy. | REQUIRED; KLayout is conservative relative to the vendor deck. |
| DRC-2 | Vendor reference | Calibre/Assura DRC is run when the proprietary tool is available; any error is a release blocker. | REQUIRED for signoff; not exercised in this repository. |
| LVS-1 | Connectivity | KLayout LVS extracts intended device classes and topology; names follow the vendor `NMOS4`/`PMOS4`/passive/diode/BJT classes. | REQUIRED. Official MOS/P2RES pass. KLayout and Magic standalone P/N diode acceptance passes 28 cases per engine; BJT PCells remain unvalidated. |
| LVS-2 | Schematic comparison | Extracted netlist matches the source schematic after pin-order normalization. | REQUIRED. |
| LVS-3 | Bulk/tap contract | MOS devices retain four terminals D/G/S/B; wells and taps are not silently shorted through unrelated contact layers. | REQUIRED. All four diode terminal-contact opens are exercised; a standalone tap-only fixture remains unexercised. |
| LVS-4 | Pad text | Vendor `POLY1TXT`, `MET1TXT`, `MET2TXT`, `MET3TXT`, and `PADTXT` labels attach to their corresponding conductors and preserve port names. | REQUIRED. `labels()`-based text semantics are exercised with a synthetic `VDD` probe and official GPIO extraction. |
| ANT-1 | Antenna | KLayout antenna deck has zero errors on the submitted top cell. | REQUIRED; diode-protection exceptions are intentionally not waived. |
| LVL-1 | Layer comparison | If a golden GDS exists, KLayout LVL reports no layer differences after the declared cell/top-level normalization. | REQUIRED for migrated vendor cells; otherwise record `NOT APPLICABLE`. |
| PEX-1 | Parasitics | Vendor Calibre PEX is the signoff authority. Open-source Magic PEX is a diagnostic check only and must not replace vendor PEX. | REQUIRED vendor signoff; KLayout PEX remains deferred by scope. |
| SIM-1 | Models | The netlist runs with the current model set and explicitly selects the intended MOS, diode, BJT, resistor, or capacitor model. | REQUIRED. ngspice and explicit Spack Xyce smoke both pass. |
| SIM-2 | Corners | Nominal and every claimed process/voltage/temperature corner complete without convergence failure. | REQUIRED for each claimed corner. |
| SIM-3 | Electrical limits | All terminal voltages/currents stay within the 5 V process and model-contract limits; no unconnected substrate or floating required terminal. | REQUIRED. |
| MPW-1 | Assembly | Pad, seal-ring, via-array, and top-level metal keep-outs are present and DRC-clean. | REQUIRED when the block is submitted in the MPW frame. `tools/check_mpw_top.py` now verifies explicitly declared evidence; the reference smoke intentionally reports no complete seal ring. |
| MPW-2 | I/O | Every external pad has a named schematic net and an explicit ESD/power intent; unused pads are documented. | REQUIRED. Official GPIO and synthetic pad-text checks preserve names such as `VDD`, `VSS`, `PAD,PAD0`…`PAD,PAD6`, and `PADR`; ESD intent remains design-specific. |
| DOC-1 | Reproducibility | Source GDS/OA paths, conversion command, top cell, deck revisions, and reports are recorded. | REQUIRED. OA hierarchy preservation is out of scope; foaHandler-derived cells are flattened references by design. |

## Status conventions

- `PASS`: exercised and observed with the required evidence.
- `FAIL`: exercised and produced a blocking error.
- `NOT EXERCISED`: prerequisite tool or artifact is unavailable; this is not a release pass.
- `NOT APPLICABLE`: the row does not apply to the submitted design and the reason is recorded.
- `INFERENCE`: a conservative open-source approximation; it does not claim vendor-equivalent signoff.

## Current repository baseline

The exercised regression is recorded in `audit/regression_2026-10-23.md`.
It covers KLayout DRC/ANT/MOS/P2RES, source-verified standalone P/N diode
extraction and W/L in KLayout/Magic, Magic MOS, ngspice, explicit Spack Xyce,
headless xschem netlisting, and deterministic MPW top preflight.
The four empty-layout diode negatives use an explicit structural mismatch;
Netgen records NOT_CHECKED, not PASS. Official BJT PCell extraction,
vendor Calibre/Assura signoff, complete seal-ring geometry, full pad ESD/power
review, Magic special-layer parity, and KLayout PEX remain outside the exercised
pass. KLayout PEX is explicitly deferred; OA hierarchy preservation is out of scope.

## Generated 9T standard-cell gate (provisional)

Scope: `/grid/ETRI050/libs.ref/ETRI050_gen_sc_9t`, using the technology under
`/grid/ETRI050/libs.tech`. This separate experimental gate does not qualify
the vendor 12T library or constitute analog/standard-cell vendor signoff.

| ID | Area | Required evidence | Status (2026-10-28, native-storage 41-cell prototype) |
|---|---|---|---|
| SC9T-1 | Geometry | DRC zero on cells, lateral MY and stacked MX rows, and narrow filler gaps. | PASS: 41 single cells; 3362 lateral + 1681 stacked pairs and 328 filled-gap cases, all zero items. |
| SC9T-2 | Connectivity | KLayout LVS and extracted transistor-level function; independent Magic/Netgen on the current GDS. | PASS: fresh corrected full verifier accepts all 41 cells, including 37/37 KLayout/Netgen and independent Magic/Netgen LVS, extracted and capacitance-PEX function/timing, actual RTL and LEF readers. |
| SC9T-3 | Antenna | KLayout ANT zero on every cell and row. | PASS: 41 single cells and the complete row/fill-gap matrix, zero items. |
| SC9T-4 | LEF | Real connected pin geometry, reciprocal cut keepouts, LEF/GDS agreement and actual pin-access routing. | PASS: 41/41 LEF audits; both same-tech 74-logic fixtures complete. Native run has 283 fillers, placement/global overflow/DRT violations 0 and streamed whole-GDS DRC/ANT 0/0. Signal-only, not PDN/STA. |
| SC9T-5 | Mixed height | 9T/18T frame DRC and a real 18T cell when one exists. | Geometry-only mixed frame DRC PASS; no real 18T logic cell qualified. |
| SC9T-6 | Liberty | Formal TT/SS/FF, claimed PVT corners, all arcs and sequential constraints. | NOT EXERCISED. Fresh intrinsic research view: 1464 delay points, 35 cells/268 tables/77 pin capacitances; structural audit and actual OpenROAD reader PASS. No formal state groups, setup/hold or signoff timing. |
| SC9T-7 | P&R | Powered and timed 12T-vs-9T block area/timing/congestion comparison. | NOT EXERCISED. The completed same-tech prestorage/native signal-only fixture is a separate geometry/access comparison, not powered/timed 12T PPA. |
| SC9T-8 | Vendor signoff | Calibre/Assura DRC/LVS/PEX on a block. | NOT EXERCISED. |

A 9T cell is **not RELEASE** until SC9T-1..8 pass or are explicitly marked
NOT APPLICABLE with a recorded reason. The implemented/skipped matrix is in
`libs.ref/ETRI050_gen_sc_9t/doc/STATUS.md`; it is not a claim of
12T-equivalent coverage. The DFF/LATCH cells are single-height 9T; all 34
vendor-named logic functions, four physical fillers and three helpers are present.
Final native-storage evidence is under
`audit/sc9t_storage_native_20261028/`: `ledger/`,
`full_verifier_corrected/`, `electrical_guard20_space_recovered/`,
`routing_prestorage/`, `routing_native/` and `characterization/`.

The experimental storage upgrade additionally requires the complete all-six
0.1/1/10 ns slew x trap/Gear2 x 200/50 ps matrix at both 20/100 fF loads.
Each bit must remain continuously at its expected rail for at least 20 us
after the final real input/control ramp settles. Strict full-time coverage,
actual maximum step, current quiet tails, KCL/charge and four-field energy
identities are required independently. The current complete same-source
matrix passes all 72 nominal cases, 144 load observations and all six
cross-integrator/step comparisons; overall `DIAGNOSTIC_PASS`.
All 66 loaded environmental observations and five DFFSR no-external-load
release checks pass with nominal extracted R/C. Maximum initialized-energy
and quiet-current relative differences are 0.709% and 2.842%, respectively,
against unchanged 5% limits. This qualifies the experimental upgrade, not
SC9T signoff release. The initial `electrical_corrected/` failure is retained.
The old aborted stop-time PWL run and initial tri-state test failures remain
archived; neither is silently promoted to acceptance. No cell/model/tolerance,
input ramp, rail threshold or coverage guard was changed by these protocol
repairs. Formal Liberty and vendor signoff remain unqualified even if the
experimental upgrade passes.

Current numerical repair: post-run vector extrema replace circuit sense
elements; waveform-equivalent collinear ramp and geometric post-edge PWL
knots resolve the stiff RC response locally. No model, cell, tolerance,
retention/rail/charge/energy gate or global maximum-step change is used.
Internal-node and per-MOS bias extrema cover one full-duration 0.1 ns,
default-trap/200 ps run per cell at both loads, not all 144 load observations.
All-point external current/KCL/energy checks cover the complete matrix.

Xyce crosscomparison is diagnostic only: ignored nonzero BSIM3 parameters,
up to 15.60% DC mismatch and one instantaneous-KCL failure prevent an
equivalent-backend or golden-reference claim. Its ngspice comparison traces
are from the pre-repair matrix. See `xyce_crosscompare_findings.json`.
