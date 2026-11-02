* ETRI 0.5um extracted netlist

* cell BUFX2
* pin Y
* pin VSS
* pin VDD
* pin A
.SUBCKT BUFX2 2 3 4 5
* net 2 Y
* net 3 VSS
* net 4 VDD
* net 5 A
* device instance $1 r0 *1 3.2,3.4 nmos4
M$1 1 5 3 3 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $2 r0 *1 9.6,3.4 nmos4
M$2 2 1 3 3 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $3 r0 *1 3.2,21.1 pmos4
M$3 1 5 4 4 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
* device instance $4 r0 *1 9.6,21.1 pmos4
M$4 2 1 4 4 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
.ENDS BUFX2
