* ETRI 0.5um extracted netlist

* cell TBUFX2
* pin VDD
* pin VSS
* pin A
* pin Y
* pin EN
.SUBCKT TBUFX2 1 2 3 4 5
* net 1 VDD
* net 2 VSS
* net 3 A
* net 4 Y
* net 5 EN
* device instance $1 r0 *1 3.2,3.4 nmos4
M$1 4 5 3 2 nmos4 L=0.5U W=3U AS=7.35P AD=4.05P PS=10.9U PD=5.7U
* device instance $2 r0 *1 6.4,3.4 nmos4
M$2 3 5 4 2 nmos4 L=0.5U W=3U AS=4.05P AD=7.65P PS=5.7U PD=11.1U
* device instance $3 r0 *1 3.2,21.1 pmos4
M$3 4 6 3 1 pmos4 L=0.5U W=6U AS=14.7P AD=8.1P PS=16.9U PD=8.7U
* device instance $4 r0 *1 6.4,21.1 pmos4
M$4 3 6 4 1 pmos4 L=0.5U W=6U AS=8.1P AD=15.3P PS=8.7U PD=17.1U
* device instance $5 r0 *1 12.8,3.4 nmos4
M$5 6 5 2 2 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $6 r0 *1 12.8,21.1 pmos4
M$6 6 5 1 1 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
.ENDS TBUFX2
