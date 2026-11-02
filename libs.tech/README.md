# Technology support files

This directory contains open-source tooling for the ETRI 0.5 µm Analog CMOS 2P3M 5 V process. The vendor OA libraries are not copied here. Use the conversion tools under `scripts/` to derive GDS from permitted vendor `layout.oa` views.

- `klayout/`: KLayout DRC, LVS, antenna, and layer-verification decks.
- `magic/`: Magic technology and PEX launcher.
- `xschem/`: xschem configuration and symbols.
- `assura/`, `calibre/`: vendor reference decks retained for comparison.
- `common/`: layer properties and shared technology metadata.
