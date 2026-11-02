# ETRI050 Netgen setup, validated against Netgen 1.5.316.
# Only MOS D/S and resistor endpoints are electrically interchangeable.
permute transistors
permute resistors
# Compare only explicit ETRI050 properties; avoid unrelated default area fields.
property default
# Netgen's property command requires the named model to exist in the input.
# Guard each rule so MOS-only, diode-only, and passive-only comparisons all work.
set etri050_models [cells list -all]
if {[lsearch -nocase -exact $etri050_models nmos4] >= 0} {
    property nmos4 tolerance {w 0.0} {l 0.0}
}
if {[lsearch -nocase -exact $etri050_models pmos4] >= 0} {
    property pmos4 tolerance {w 0.0} {l 0.0}
}
if {[lsearch -nocase -exact $etri050_models pdiode] >= 0} {
    property pdiode tolerance {w 0.0} {l 0.0}
}
if {[lsearch -nocase -exact $etri050_models ndiode] >= 0} {
    property ndiode tolerance {w 0.0} {l 0.0}
}

# Resistor geometry is the foundry W/L contract; resistance values are not a
# substitute for extracted dimensions. PIP plate capacitance uses Netgen's exact value.
if {[lsearch -nocase -exact $etri050_models p2res] >= 0} {
    property p2res tolerance {w 0.0} {l 0.0}
}
if {[lsearch -nocase -exact $etri050_models p2hres] >= 0} {
    property p2hres tolerance {w 0.0} {l 0.0}
}
if {[lsearch -nocase -exact $etri050_models pipcap] >= 0} {
    property pipcap tolerance {value 0.0}
}
