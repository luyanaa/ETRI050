# SPICE model status

`05cmos_model_260210.lib` is the vendor-supplied nominal model file. It defines:

- `nmos4`, `pmos4`
- `pdiode`, `ndiode`
- `pnp2`, `pnp5`, `pnp10`
- `p2res`, `pipcap_i`

The vendor PCell/cellmap also names `p2hres`, `npn2`, `npn5`, and `npn10`, but
those electrical models are absent from every supplied `Model_Parameter` file
(the `.lib` and `.scs` variants). They are therefore intentionally not replaced
with guessed parameters. Any netlist selecting one is not release-simulatable
until vendor or measured parameters are supplied.

`05cmos_model_260210_open.lib` is a status-documented include entry point; it
is not a substitute model file.
