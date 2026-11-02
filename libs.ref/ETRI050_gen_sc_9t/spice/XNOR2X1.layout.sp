* ETRI 0.5um extracted netlist

* cell XNOR2X1
* pin VSS
* pin B
* pin Y
* pin A
* pin VDD
.SUBCKT XNOR2X1 1 3 5 7 8
* net 1 VSS
* net 3 B
* net 5 Y
* net 7 A
* net 8 VDD
* device instance $1 r0 *1 21.85,4.9 nmos4
M$1 5 2 4 1 nmos4 L=0.5U W=6U AS=14.7P AD=16.8P PS=16.9U PD=17.6U
* device instance $2 r0 *1 12.4,4.9 nmos4
M$2 4 3 1 1 nmos4 L=0.5U W=6U AS=11.1P AD=8.1P PS=15.7U PD=8.7U
* device instance $3 r0 *1 15.6,4.9 nmos4
M$3 1 7 4 1 nmos4 L=0.5U W=6U AS=8.1P AD=13.8P PS=8.7U PD=16.6U
* device instance $4 r0 *1 3.5,4.9 nmos4
M$4 6 7 2 1 nmos4 L=0.5U W=6U AS=16.5P AD=6.3P PS=17.5U PD=8.1U
* device instance $5 r0 *1 6.1,4.9 nmos4
M$5 1 3 6 1 nmos4 L=0.5U W=6U AS=6.3P AD=16.5P PS=8.1U PD=17.5U
* device instance $6 r0 *1 21.85,21.1 pmos4
M$6 5 2 8 8 pmos4 L=0.5U W=6U AS=14.7P AD=16.8P PS=16.9U PD=17.6U
* device instance $7 r0 *1 12.4,19.6 pmos4
M$7 9 3 8 8 pmos4 L=0.5U W=9U AS=16.65P AD=12.15P PS=21.7U PD=11.7U
* device instance $8 r0 *1 15.6,19.6 pmos4
M$8 5 7 9 8 pmos4 L=0.5U W=9U AS=12.15P AD=20.7P PS=11.7U PD=22.6U
* device instance $9 r0 *1 3.5,21.1 pmos4
M$9 2 7 8 8 pmos4 L=0.5U W=6U AS=15.3P AD=6.3P PS=17.1U PD=8.1U
* device instance $10 r0 *1 6.1,21.1 pmos4
M$10 8 3 2 8 pmos4 L=0.5U W=6U AS=6.3P AD=15.3P PS=8.1U PD=17.1U
.ENDS XNOR2X1
