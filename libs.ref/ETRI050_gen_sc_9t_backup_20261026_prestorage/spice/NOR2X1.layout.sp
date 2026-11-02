* ETRI 0.5um extracted netlist

* cell NOR2X1
* pin VDD
* pin VSS
* pin Y
* pin A
* pin B
.SUBCKT NOR2X1 1 2 3 4 5
* net 1 VDD
* net 2 VSS
* net 3 Y
* net 4 A
* net 5 B
* device instance $1 r0 *1 3.5,3.4 nmos4
M$1 3 4 2 2 nmos4 L=0.5U W=3U AS=7.65P AD=3.15P PS=11.1U PD=5.1U
* device instance $2 r0 *1 6.1,3.4 nmos4
M$2 2 5 3 2 nmos4 L=0.5U W=3U AS=3.15P AD=7.65P PS=5.1U PD=11.1U
* device instance $3 r0 *1 3.5,19.6 pmos4
M$3 6 4 1 1 pmos4 L=0.5U W=9U AS=22.95P AD=9.45P PS=23.1U PD=11.1U
* device instance $4 r0 *1 6.1,19.6 pmos4
M$4 3 5 6 1 pmos4 L=0.5U W=9U AS=9.45P AD=22.95P PS=11.1U PD=23.1U
.ENDS NOR2X1
