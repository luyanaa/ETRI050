# ETRI050_fd_sc_12t — ported vendor 12T views

Local port of the vendor ETRI 0.5 µm 2P3M 5 V 12T standard-cell library:

- `lib/ETRI050_fd_sc_12t__tt_5v00_25c.lib`
- `lef/ETRI050_fd_sc_12t.lef`, `lef/ETRI050_fd_sc_12t_tech.lef`
- `gds/ETRI050_fd_sc_12t.gds`
- `cdl/ETRI050_fd_sc_12t.cdl`
- `verilog/ETRI050_fd_sc_12t.v`

Source: `../../_analysis/factory/NSPL_0p5um_Digital_CMOS_2P3M_5V_V1p1_12T_*`.

The vendor data provides only a TT / 5.0 V / 25 °C Liberty corner.  It is a
bring-up timing model, not a multi-corner signoff library.

The high-density generated 9T prototype is documented separately at
`../ETRI050_gen_sc_9t`; it has no Liberty yet and is not used as the timing
model here.
