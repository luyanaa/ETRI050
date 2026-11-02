* ETRI 0.5um extracted netlist

* cell TGX1
* pin VDD
* pin VSS
* pin A
* pin Y
* pin EN
* pin ENB
.SUBCKT TGX1 1 2 3 4 5 6
* net 1 VDD
* net 2 VSS
* net 3 A
* net 4 Y
* net 5 EN
* net 6 ENB
* device instance $1 r0 *1 5.75,3.4 nmos4
M$1 4 5 3 2 nmos4 L=0.5U W=3U AS=15P AD=16.8P PS=16U PD=17.2U
* device instance $2 r0 *1 5.75,21.1 pmos4
M$2 4 6 3 1 pmos4 L=0.5U W=6U AS=30P AD=33.6P PS=22U PD=23.2U
.ENDS TGX1
