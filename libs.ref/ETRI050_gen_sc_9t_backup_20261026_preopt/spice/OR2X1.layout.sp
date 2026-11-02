* ETRI 0.5um extracted netlist

* cell OR2X1
* pin Y
* pin VSS
* pin VDD
* pin A
* pin B
.SUBCKT OR2X1 2 3 4 5 6
* net 2 Y
* net 3 VSS
* net 4 VDD
* net 5 A
* net 6 B
* device instance $1 r0 *1 3.5,3.4 nmos4
M$1 1 5 3 3 nmos4 L=0.5U W=3U AS=7.65P AD=3.15P PS=11.1U PD=5.1U
* device instance $2 r0 *1 6.1,3.4 nmos4
M$2 3 6 1 3 nmos4 L=0.5U W=3U AS=3.15P AD=7.65P PS=5.1U PD=11.1U
* device instance $3 r0 *1 12.8,3.4 nmos4
M$3 2 1 3 3 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $4 r0 *1 3.5,19.6 pmos4
M$4 7 5 4 4 pmos4 L=0.5U W=9U AS=22.95P AD=9.45P PS=23.1U PD=11.1U
* device instance $5 r0 *1 6.1,19.6 pmos4
M$5 1 6 7 4 pmos4 L=0.5U W=9U AS=9.45P AD=22.95P PS=11.1U PD=23.1U
* device instance $6 r0 *1 12.8,21.1 pmos4
M$6 2 1 4 4 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
.ENDS OR2X1
