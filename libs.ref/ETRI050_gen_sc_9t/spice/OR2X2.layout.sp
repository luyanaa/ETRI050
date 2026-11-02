* ETRI 0.5um extracted netlist

* cell OR2X2
* pin VSS
* pin B
* pin A
* pin Y
* pin VDD
.SUBCKT OR2X2 1 2 4 5 6
* net 1 VSS
* net 2 B
* net 4 A
* net 5 Y
* net 6 VDD
* device instance $1 r0 *1 12.2,3.4 nmos4
M$1 5 3 1 1 nmos4 L=0.5U W=3U AS=5.55P AD=3.15P PS=9.7U PD=5.1U
* device instance $2 r0 *1 14.8,3.4 nmos4
M$2 1 3 5 1 nmos4 L=0.5U W=3U AS=3.15P AD=6.75P PS=5.1U PD=10.5U
* device instance $3 r0 *1 3.5,3.4 nmos4
M$3 3 4 1 1 nmos4 L=0.5U W=3U AS=7.65P AD=3.15P PS=11.1U PD=5.1U
* device instance $4 r0 *1 6.1,3.4 nmos4
M$4 1 2 3 1 nmos4 L=0.5U W=3U AS=3.15P AD=7.65P PS=5.1U PD=11.1U
* device instance $5 r0 *1 12.2,21.1 pmos4
M$5 5 3 6 6 pmos4 L=0.5U W=6U AS=11.1P AD=6.3P PS=15.7U PD=8.1U
* device instance $6 r0 *1 14.8,21.1 pmos4
M$6 6 3 5 6 pmos4 L=0.5U W=6U AS=6.3P AD=13.5P PS=8.1U PD=16.5U
* device instance $7 r0 *1 3.5,19.6 pmos4
M$7 7 4 6 6 pmos4 L=0.5U W=9U AS=22.95P AD=9.45P PS=23.1U PD=11.1U
* device instance $8 r0 *1 6.1,19.6 pmos4
M$8 3 2 7 6 pmos4 L=0.5U W=9U AS=9.45P AD=22.95P PS=11.1U PD=23.1U
.ENDS OR2X2
