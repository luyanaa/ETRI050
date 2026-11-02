# ETRI050 0.5 um 2P3M 5 V standard-cell library
# Vendor 12T views ported into the OpenRAM technology tree for LibreLane.

set ::env(PROCESS) 500
set ::env(DEF_UNITS_PER_MICRON) 1000
set ::env(VDD_PIN) "VDD"
set ::env(GND_PIN) "VSS"
set ::env(VDD_PIN_VOLTAGE) "5.00"
set ::env(GND_PIN_VOLTAGE) "0.00"
set ::env(SCL_POWER_PINS) "VDD"
set ::env(SCL_GROUND_PINS) "VSS"

if { ![info exist ::env(STD_CELL_LIBRARY)] } {
    set ::env(STD_CELL_LIBRARY) ETRI050_fd_sc_12t
}
set ::env(LIB) [dict create]
dict set ::env(LIB) *_tt_5v00_25c \
    "$::env(PDK_ROOT)/$::env(PDK)/libs.ref/$::env(STD_CELL_LIBRARY)/lib/$::env(STD_CELL_LIBRARY)__tt_5v00_25c_librelane.lib"

set ::env(STA_CORNERS) "nom_tt_5v00_25c"
set ::env(DEFAULT_CORNER) "nom_tt_5v00_25c"
set ::env(TIMING_VIOLATION_CORNERS) "*"

set ::env(TECH_LEFS) [dict create]
dict set ::env(TECH_LEFS) nom_* \
    "$::env(PDK_ROOT)/$::env(PDK)/libs.ref/$::env(STD_CELL_LIBRARY)/lef/${::env(STD_CELL_LIBRARY)}_tech_librelane.lef"
set ::env(CELL_LEFS) "$::env(PDK_ROOT)/$::env(PDK)/libs.ref/$::env(STD_CELL_LIBRARY)/lef/$::env(STD_CELL_LIBRARY).lef"
set ::env(CELL_GDS) [glob "$::env(PDK_ROOT)/$::env(PDK)/libs.ref/$::env(STD_CELL_LIBRARY)/gds/*.gds"]
set ::env(CELL_VERILOG_MODELS) \
    "$::env(PDK_ROOT)/$::env(PDK)/libs.ref/$::env(STD_CELL_LIBRARY)/verilog/$::env(STD_CELL_LIBRARY)_blackbox.v"
set ::env(CELL_CDLS) \
    "$::env(PDK_ROOT)/$::env(PDK)/libs.ref/$::env(STD_CELL_LIBRARY)/cdl/$::env(STD_CELL_LIBRARY).cdl"

set ::env(PLACE_SITE) "core"
set ::env(FP_TRACKS_INFO) "$::env(PDK_ROOT)/$::env(PDK)/libs.tech/librelane/tracks.info"
set ::env(FP_TAPCELL_DIST) 0
set ::env(DPL_CELL_PADDING) 0
set ::env(GPL_CELL_PADDING) 0
set ::env(IO_PIN_H_LAYER) "MET3"
set ::env(IO_PIN_V_LAYER) "MET2"

set ::env(METAL_LAYER_NAMES) "MET1 MET2 MET3"
set ::env(RT_MIN_LAYER) "MET1"
set ::env(RT_MAX_LAYER) "MET3"
set ::env(DRT_MIN_LAYER) "MET1"
set ::env(GRT_LAYER_ADJUSTMENTS) "0,0,0"

set ::env(PRIMARY_GDSII_STREAMOUT_TOOL) "klayout"
set ::env(OUTPUT_CAP_LOAD) 0.1
set ::env(MAX_FANOUT_CONSTRAINT) 10
set ::env(CLOCK_UNCERTAINTY_CONSTRAINT) 0.05
set ::env(CLOCK_TRANSITION_CONSTRAINT) 0.5
set ::env(TIME_DERATING_CONSTRAINT) 0.05
set ::env(IO_DELAY_CONSTRAINT) 0.2
set ::env(CELL_PAD_EXCLUDE) ""
set ::env(SYNTH_EXCLUDED_CELL_FILE) "$::env(PDK_ROOT)/$::env(PDK)/libs.tech/librelane/ETRI050_fd_sc_12t/synth_excluded.cells"
set ::env(PNR_EXCLUDED_CELL_FILE) "$::env(PDK_ROOT)/$::env(PDK)/libs.tech/librelane/ETRI050_fd_sc_12t/pnr_excluded.cells"
set ::env(PDN_ENABLE_GLOBAL_CONNECTIONS) 1
set ::env(PDN_RAIL_WIDTH) 1.0
set ::env(PDN_RAIL_LAYER) "MET1"
set ::env(PDN_CORE_RING_VWIDTH) 1.2
set ::env(PDN_CORE_RING_HWIDTH) 1.2
set ::env(PDN_CORE_RING_VSPACING) 1.0
set ::env(PDN_CORE_RING_HSPACING) 1.0
set ::env(PDN_CORE_RING_VOFFSET) 2.0
set ::env(PDN_CORE_RING_HOFFSET) 2.0
set ::env(PDN_RAIL_OFFSET) 0
set ::env(PDN_VERTICAL_LAYER) "MET2"
set ::env(PDN_HORIZONTAL_LAYER) "MET3"
set ::env(PDN_VWIDTH) 1.0
set ::env(PDN_HWIDTH) 1.2
set ::env(PDN_VSPACING) 1.2
set ::env(PDN_HSPACING) 1.2
set ::env(PDN_VOFFSET) 0
set ::env(PDN_HOFFSET) 0
set ::env(PDN_VPITCH) 6.4
set ::env(PDN_HPITCH) 6.0

set ::env(CTS_MAX_SLEW) 1.0
set ::env(CTS_MAX_CAP) 1.2
set ::env(CTS_ROOT_BUFFER) "CLKBUFX4"
set ::env(CTS_CLK_BUFFER_LIST) "CLKBUFX1 CLKBUFX2 CLKBUFX4"
set ::env(SYNTH_DRIVING_CELL) "BUFX4/Y"
set ::env(SYNTH_CLK_DRIVING_CELL) "CLKBUFX4/Y"
set ::env(SYNTH_BUFFER_CELL) "BUFX4/A/Y"
set ::env(SYNTH_TIEHI_CELL) "TIEHIX1/Y"
set ::env(SYNTH_TIELO_CELL) "TIELOX1/Y"
set ::env(FILL_CELLS) "FILLX*"
set ::env(DECAP_CELLS) ""

set ::env(NETGEN_SETUP) "$::env(PDK_ROOT)/$::env(PDK)/libs.tech/netgen/etri050_setup.tcl"
set ::env(MAGICRC) "$::env(PDK_ROOT)/$::env(PDK)/libs.tech/magic/ETRI050.magicrc"
set ::env(MAGIC_TECH) "$::env(PDK_ROOT)/$::env(PDK)/libs.tech/magic/SCN3ME_SUBM.10.ETRI.tech"
set ::env(MAGIC_PDK_SETUP) "$::env(PDK_ROOT)/$::env(PDK)/libs.tech/magic/ETRI050.tcl"
set ::env(KLAYOUT_TECH) "$::env(PDK_ROOT)/$::env(PDK)/libs.tech/common/layers.lyp"
set ::env(KLAYOUT_PROPERTIES) "$::env(PDK_ROOT)/$::env(PDK)/libs.tech/common/layers.lyp"
set ::env(KLAYOUT_DEF_LAYER_MAP) "$::env(PDK_ROOT)/$::env(PDK)/libs.tech/common/layers.lyp"
set ::env(RCX_RULESETS) [dict create]
set ::env(KLAYOUT_DRC_RUNSET) "$::env(PDK_ROOT)/$::env(PDK)/libs.tech/klayout/etri_05um_converted_final.drc"
set ::env(KLAYOUT_LVS_SCRIPT) "$::env(PDK_ROOT)/$::env(PDK)/libs.tech/klayout/etri_05um.lvs"


set ::env(LAYERS_RC) [dict create]
foreach layer {MET1 MET2 MET3} {
    dict set ::env(LAYERS_RC) "*" $layer res 0.05
    dict set ::env(LAYERS_RC) "*" $layer cap 0.0002
}
set ::env(SIGNAL_WIRE_RC_LAYERS) "MET1 MET2 MET3"
set ::env(VIAS_R) [dict create]
dict set ::env(VIAS_R) "*" VIA1 res 1.0
dict set ::env(VIAS_R) "*" VIA2 res 1.0

