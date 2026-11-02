# KLayout decks

These are the canonical open-source KLayout entry points:

- `etri_05um_converted_final.drc`: conservative open DRC derived from the vendor Calibre/Assura rules.
- `etri_05um.lvs`: device/net connectivity extraction for MOS, resistor, capacitor, diode, and BJT classes.
- `etri_05um_ant.drc`: antenna checks.
- `etri_05um_lvl.py`: layer verification.

The LVS deck derives vendor diode and BJT terminal regions, uses contact-gated
well taps, and imports `POLY1TXT`, `MET1TXT`, `MET2TXT`, `MET3TXT`, and `PADTXT`
with `labels()` rather than treating text-layer polygons as conductors. Focused
synthetic and official-GDS evidence is recorded in `audit/regression_2026-10-22.md`.

KLayout PEX is intentionally deferred. Magic PEX is diagnostic only, and vendor
Calibre PEX remains the signoff authority. The relocated canonical directory is
`/grid/ETRI050/libs.tech/klayout`; no top-level `tech/klayout` compatibility
copies are installed by this delivery.
