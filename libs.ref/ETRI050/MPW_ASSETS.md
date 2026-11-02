# MPW reference assets

The repository includes the authorized vendor GDS references
`ETRI_NSPL_GPIO_250610.gds` and `MPW_PAD_28pin.gds`. The latter contains the
28-pin frame reference; the former contains GPIO/pad support cells. The vendor
PCell inventory also has `via1`, `via2`, `via1_array`, `via2_array`,
`sealring_unit`, and `sealring_corner` OA views.

The OA views are not copied into this repository. Use `tools/oa_to_gds.py` in
authorized environments to derive per-cell GDS. The current foaHandler path
flattens each cell and does not preserve OA hierarchy; therefore these assets
are references, not a complete assembled MPW submission. The top-level
preflight checker reports only explicitly declared evidence and does not infer a
seal ring, pad assignment, or ESD intent from asset names.
