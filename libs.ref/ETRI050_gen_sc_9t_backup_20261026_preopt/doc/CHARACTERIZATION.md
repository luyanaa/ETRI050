# LEF and Liberty characterization (research only)

**Status: research view, not signoff.** AGENTS.md section 1 forbids using the
ETRI050 study model cards for a formal Liberty timing library. Everything below
is therefore labelled `_research`, reproducible from the decks kept in
`audit/char_*/decks`, and must not be shipped or quoted as an ETRI guarantee.

## 1. LEF versus GDS

`tools/audit_lef.py` checks, for every MACRO:

* `SIZE` against the GDS `BOUNDARY` extent,
* `SITE` against the cell height (27 um, or 54 um for an 18T cell),
* every signal `PIN` rectangle against the MET1 that the GDS actually contains,
* that power pins sit on the abutment rails.

The first run found 26/40 clean: composite cells declared a 3.8 um tall pin band
while the child cores draw pads 0.1..0.8 um shorter, so the LEF promised metal
the GDS did not have. `tools/gen_sc_9t.py` now runs `publish_pin_metal` before
writing the LEF, publishing the drawn piece that carries each label. Power pins
stay as abutment contracts because the row assembler joins them.

Result after the fix: **40/40 macros clean**, and the KLayout ledger still
reports DRC 40/40, LVS 36/36, size 40/40, row matrix 0.

## 2. Delay characterization

`tools/char_spice.py --mode delay` builds one ngspice deck per (cell, toggling
input, input slew). Each deck instantiates the cell once per output load, so a
single transient yields the whole load sweep. It measures

```text
cell_rise / cell_fall     input 50 %  ->  output 50 %
rise_transition / fall_transition     10 % <-> 90 % of the output swing
```

from the dumped waveform (ngspice `.meas` is not used: its `when` syntax and
interval handling proved unreliable, and post-processing the waveform is
deterministic).

Conditions: VDD 5.0 V, 25 C, `libs.tech/models/05cmos_model_260210.lib` MOS
section, loads 5/10/20 fF, input slews 0.1/0.5 ns, other inputs held at the
level that lets the output respond (high for AND/NAND/OAI, low for OR/NOR/AOI;
the driver retries with the complement if nothing switches).

Runs are cached under `audit/char_*/raw` and resumed, so an interrupted sweep
restarts from where it stopped.

## 3. Input capacitance

`--mode cin` drives each input with a 1 us 0->5 V ramp through a 0 V sense
source and integrates the pin current; `C = Q / 5 V`. The value is the total
load the pin presents with the other inputs tied, i.e. it includes the poly
overlap that the PDK quotes as 5 fF/um for NMOS and 6.8 fF/um for PMOS.

## 4. Sequential arcs

`--mode seq` drives CLK at 4 ns with D alternating at half that rate and
measures clock-to-output at each load. Setup/hold is **not** measured: it needs a
data-edge sweep per flop and is listed as a known gap rather than guessed.

## 5. Liberty output

`tools/char_liberty.py` merges the three JSON files into
`libs.ref/ETRI050_gen_sc_9t/lib/ETRI050_gen_sc_9t_9t_research.lib`:

* `cell_rise`/`cell_fall`/`rise_transition`/`fall_transition` as 2x3 NLDM tables
  (index_1 = input slew in ns, index_2 = load in fF),
* per-pin capacitance from `cin.json`,
* clock-to-output arcs from `sequential.json` for the three flops,
* `area` from the LEF `SIZE`.

The generated header repeats the non-signoff restriction three times and the
library name carries `_research`.

## Known gaps

* One corner only (typical card, 25 C): no SS/FF, no temperature sweep.
* Two slews and three loads: coarse for interpolation; a production flow wants
  7x7.
* Setup/hold, recovery/removal and clock-to-Q min/max are not characterized.
* Pass gates (TGX1/TBUF) and tri-state enable arcs are only measured as plain
  combinational cells; the high-Z behaviour is not modelled.
* The transistor cards are the ETRI050 study models, so the numbers carry their
  uncertainty; they are useful for relative comparisons inside this library, not
  for absolute silicon correlation.


## 6. Measured coverage (2026-10-25)

```text
delay sweep        29 cells, 1200 points   (2 slews x 3 loads x every toggling input)
input capacitance  34 cells,  74 pins      (two non-physical values dropped, see below)
clock-to-output     3 cells,  10 points    (DFFSRX1, LATCHSRX1, LATCHX1)
Liberty output     30 cells,  53 timing arcs, 62 pin capacitances
```

Representative numbers at 5 V / 25 C, 10 fF, 0.1 ns input slew:

| Cell | tpHL | tpLH | Cin (pin A) |
|---|---:|---:|---:|
| INVX1 | 67.9 ps | 66.9 ps | 19.5 fF |
| DFFSRX1 clk->Q | 302 ps (rise) | - | - |

Two measurements were rejected as non-physical and are documented rather than
silently published:

* `LATCHX1.D` and `DFFNEGX1.D` integrated ~103 pF. Those pins drive a
  transmission gate whose far side is an undriven storage node during the
  capacitance ramp, so the integration picks up a DC path instead of a gate.
  Both entries are dropped and the Liberty leaves those pins at 0.
* The same applies to `LATCHX1.EN` (3.0 fF): the enable drives two gates but the
  channel is not in a defined state during the ramp, so the value is too small.

The clock-to-output label `clk_rise`/`clk_fall` is literal for the three flops;
for the level-sensitive latches the "clock" pin is `EN`, which the Liberty arc
still points at through `related_pin : "CLK"` only for the flop cells.

## 7. What is still missing

* `AOI22X1` and `OAI22X1` have no delay data: their four inputs need a mixed
  hold pattern that the automatic high/low retry cannot find (holding all three
  others low leaves the output constant). A per-cell pattern is already in
  `HOLD_PATTERN` but the decks were not added to this sweep.
* Setup/hold, recovery/removal, min/max corners and power are not characterized.
* Pass gates and tri-state cells are measured as plain combinational blocks; the
  high-Z state is not modelled.

### Sequential coverage note

`DFFPOSX1` and `DFFNEGX1` produce no clock-to-output arc with the current
stimulus: their Q sits near 0.4 V for the whole 24 ns window, so the flop never
resolves even with D offset to 2 ns (mid-low phase) and both clock polarities
searched. `DFFSRX1` (293..302 ps at 5/10 fF) and the two latches do measure, so
the deck structure is sound and the issue is specific to those two cells'
internal state after the DC operating point. They are left without a clock arc
rather than given a guessed number.
