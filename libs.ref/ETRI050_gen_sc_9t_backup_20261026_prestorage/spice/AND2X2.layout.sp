* ETRI 0.5um extracted netlist

* cell AND2X2
* pin VSS
* pin A
* pin B
* pin Y
* pin VDD
.SUBCKT AND2X2 1 2 3 5 7
* net 1 VSS
* net 2 A
* net 3 B
* net 5 Y
* net 7 VDD
* device instance $1 r0 *1 3.5,4.9 nmos4
M$1 6 2 4 1 nmos4 L=0.5U W=6U AS=16.5P AD=6.3P PS=17.5U PD=8.1U
* device instance $2 r0 *1 6.1,4.9 nmos4
M$2 1 3 6 1 nmos4 L=0.5U W=6U AS=6.3P AD=16.5P PS=8.1U PD=17.5U
* device instance $3 r0 *1 12.2,3.4 nmos4
M$3 5 4 1 1 nmos4 L=0.5U W=3U AS=5.55P AD=3.15P PS=9.7U PD=5.1U
* device instance $4 r0 *1 14.8,3.4 nmos4
M$4 1 4 5 1 nmos4 L=0.5U W=3U AS=3.15P AD=6.75P PS=5.1U PD=10.5U
* device instance $5 r0 *1 12.2,21.1 pmos4
M$5 5 4 7 7 pmos4 L=0.5U W=6U AS=11.1P AD=6.3P PS=15.7U PD=8.1U
* device instance $6 r0 *1 14.8,21.1 pmos4
M$6 7 4 5 7 pmos4 L=0.5U W=6U AS=6.3P AD=13.5P PS=8.1U PD=16.5U
* device instance $7 r0 *1 3.5,21.1 pmos4
M$7 4 2 7 7 pmos4 L=0.5U W=6U AS=15.3P AD=6.3P PS=17.1U PD=8.1U
* device instance $8 r0 *1 6.1,21.1 pmos4
M$8 7 3 4 7 pmos4 L=0.5U W=6U AS=6.3P AD=15.3P PS=8.1U PD=17.1U
.ENDS AND2X2
