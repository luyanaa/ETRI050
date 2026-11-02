* ETRI 0.5um extracted netlist

* cell NOR2X1
* pin Y
* pin VSS
* pin A
* pin B
* pin VDD
.SUBCKT NOR2X1 1 2 3 4 5
* net 1 Y
* net 2 VSS
* net 3 A
* net 4 B
* net 5 VDD
* device instance $1 r0 *1 3.5,3.4 nmos4
M$1 1 3 2 2 nmos4 L=0.5U W=3U AS=7.65P AD=3.15P PS=11.1U PD=5.1U
* device instance $2 r0 *1 6.1,3.4 nmos4
M$2 2 4 1 2 nmos4 L=0.5U W=3U AS=3.15P AD=7.65P PS=5.1U PD=11.1U
* device instance $3 r0 *1 3.5,19.6 pmos4
M$3 6 3 5 5 pmos4 L=0.5U W=9U AS=22.95P AD=9.45P PS=23.1U PD=11.1U
* device instance $4 r0 *1 6.1,19.6 pmos4
M$4 1 4 6 5 pmos4 L=0.5U W=9U AS=9.45P AD=22.95P PS=11.1U PD=23.1U
.ENDS NOR2X1
