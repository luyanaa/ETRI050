* ETRI 0.5um extracted netlist

* cell BUFX2
* pin A
* pin Y
* pin VDD
* pin VSS
.SUBCKT BUFX2 2 3 4 5
* net 2 A
* net 3 Y
* net 4 VDD
* net 5 VSS
* device instance $1 r0 *1 3.2,3.4 nmos4
M$1 1 2 5 5 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $2 r0 *1 3.2,21.1 pmos4
M$2 1 2 4 4 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
* device instance $3 r0 *1 9.6,3.4 nmos4
M$3 3 1 5 5 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $4 r0 *1 9.6,21.1 pmos4
M$4 3 1 4 4 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
.ENDS BUFX2
