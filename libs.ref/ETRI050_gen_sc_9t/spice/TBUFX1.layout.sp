* ETRI 0.5um extracted netlist

* cell TBUFX1
* pin VDD
* pin VSS
* pin A
* pin Y
* pin EN
.SUBCKT TBUFX1 1 2 3 4 5
* net 1 VDD
* net 2 VSS
* net 3 A
* net 4 Y
* net 5 EN
* device instance $1 r0 *1 4.8,3.4 nmos4
M$1 4 5 3 2 nmos4 L=0.5U W=3U AS=12.15P AD=12.75P PS=14.1U PD=14.5U
* device instance $2 r0 *1 4.8,21.1 pmos4
M$2 4 6 3 1 pmos4 L=0.5U W=6U AS=24.3P AD=25.5P PS=20.1U PD=20.5U
* device instance $3 r0 *1 12.8,3.4 nmos4
M$3 6 5 2 2 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $4 r0 *1 12.8,21.1 pmos4
M$4 6 5 1 1 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
.ENDS TBUFX1
