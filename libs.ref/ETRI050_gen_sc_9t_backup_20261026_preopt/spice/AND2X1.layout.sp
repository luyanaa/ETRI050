* ETRI 0.5um extracted netlist

* cell AND2X1
* pin VSS
* pin A
* pin B
* pin Y
* pin VDD
.SUBCKT AND2X1 1 2 3 5 7
* net 1 VSS
* net 2 A
* net 3 B
* net 5 Y
* net 7 VDD
* device instance $1 r0 *1 12.8,3.4 nmos4
M$1 5 4 1 1 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $2 r0 *1 3.5,4.9 nmos4
M$2 6 2 4 1 nmos4 L=0.5U W=6U AS=16.5P AD=6.3P PS=17.5U PD=8.1U
* device instance $3 r0 *1 6.1,4.9 nmos4
M$3 1 3 6 1 nmos4 L=0.5U W=6U AS=6.3P AD=16.5P PS=8.1U PD=17.5U
* device instance $4 r0 *1 3.5,21.1 pmos4
M$4 4 2 7 7 pmos4 L=0.5U W=6U AS=15.3P AD=6.3P PS=17.1U PD=8.1U
* device instance $5 r0 *1 6.1,21.1 pmos4
M$5 7 3 4 7 pmos4 L=0.5U W=6U AS=6.3P AD=15.3P PS=8.1U PD=17.1U
* device instance $6 r0 *1 12.8,21.1 pmos4
M$6 5 4 7 7 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
.ENDS AND2X1
