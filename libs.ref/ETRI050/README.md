# ETRI050 reference geometry policy

This reference directory intentionally does not copy proprietary Cadence OA
views or the 12T standard-cell library. Layout generation has two supported
paths:

1. Use the vendor `layout.oa` PCell views only in an authorized environment and
   convert them with `tools/oa_to_gds.py`.
2. Generate open GDS directly with the layer map and the published geometry
   contracts in `libs.tech/klayout`.

The vendor PCell inventory confirms usable views for MOS, diodes, BJTs, P2RES,
P2HRES, PIPCAP, taps, contacts, vias, pad, and seal-ring units. Generated
reference assets must be independently checked by DRC/LVS; the presence of a
PCell view is not signoff evidence. The authorized foaHandler conversion
flattens each converted cell, so OA hierarchy preservation is explicitly out
of scope for this open PDK.
