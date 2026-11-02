# ETRI 0.5um NSPL xschem symbols

The symbols in `symbols/` expose the vendor LVS names and pin contracts:

| Symbol | Model | Terminals |
|---|---|---|
| `nmos4.sym`, `pmos4.sym` | `nmos4`, `pmos4` | D, G, S, B |
| `p2res.sym` | `p2res` | PLUS, MINUS |
| `p2hres.sym` | `p2hres` | PLUS, MINUS |
| `pipcap.sym` | `pipcap_i` | PLUS, MINUS |
| `pnp.sym` | `pnp10` | C, B, E |
| `npn.sym` | `npn10` | C, B, E |
| `pdiode.sym`, `ndiode.sym` | `pdiode`, `ndiode` | PLUS, MINUS |

The default model file is `../models/05cmos_model_260210.lib`. That vendor file
contains pnp2/pnp5/pnp10 but does not contain electrical models for P2HRES or
npn2/npn5/npn10. The symbols remain available for schematic capture, but a
release simulation using those models is blocked until measured/vendor
parameters are supplied; no guessed fallback is installed.

The NPN and P2HRES symbols are capture-only until those parameters are supplied.
