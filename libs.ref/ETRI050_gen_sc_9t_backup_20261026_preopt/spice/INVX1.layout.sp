* ETRI 0.5um extracted netlist

* cell INVX1
* pin Y
* pin VSS
* pin A
* pin VDD
.SUBCKT INVX1 1 2 3 4
* net 1 Y
* net 2 VSS
* net 3 A
* net 4 VDD
* device instance $1 r0 *1 3.2,3.4 nmos4
M$1 1 3 2 2 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $2 r0 *1 3.2,21.1 pmos4
M$2 1 3 4 4 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
.ENDS INVX1
