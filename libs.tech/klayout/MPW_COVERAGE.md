# MPW check coverage

The open decks cover the vendor layer IDs for MOS, wells, taps, contacts,
VIA1/VIA2, MET1/MET2/MET3, PAD, ESD, BJT, DIODE, LVSD, NODRC, and the marker
layers used by the analog PCells.

- DRC: pad geometry, contact/via enclosure, ESD/latch-up, BJT, diode, resistor,
  capacitor, and metal rules are implemented in `etri_05um_converted_final.drc`.
- LVS: all nine vendor device classes, vendor-derived diode/BJT terminal regions,
  contact-gated tap connectivity, and the four-terminal MOS contract are
  represented in `etri_05um.lvs`.
- LVS text ports: vendor text layers are imported through `labels()`; synthetic
  and official GPIO checks preserve named nets such as `VDD`, `VSS`, `PAD,PAD0`,
  and `PADR`, while arbitrary text-layer polygons remain non-conductive.
- ANT: poly/metal/contact/via ratios are checked conservatively; diode-protected
  exceptions are intentionally not waived.
- LVL: arbitrary layer XOR is available through `etri_05um_lvl.py`.
- MPW preflight: `tools/check_mpw_top.py` verifies explicit manifest evidence for
  top, frame, pad, via-array, seal-ring, and keep-out requirements. The checked-in
  reference smoke intentionally has no complete seal ring.

This is an open-source regression baseline, not a vendor signoff claim. Vendor
Calibre/Assura signoff, complete submitted-frame seal-ring geometry, pad ESD/
power intent, Magic special-layer parity, and KLayout PEX remain design-specific
or deferred obligations. OA hierarchy preservation is out of scope because the
current authorized foaHandler conversion flattens each cell.
