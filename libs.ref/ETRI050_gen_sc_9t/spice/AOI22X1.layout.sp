* ETRI 0.5um extracted netlist

* cell AOI22X1
* pin VSS
* pin A
* pin B
* pin C
* pin D
* pin Y
* pin VDD
.SUBCKT AOI22X1 1 2 3 4 5 6 9
* net 1 VSS
* net 2 A
* net 3 B
* net 4 C
* net 5 D
* net 6 Y
* net 9 VDD
* device instance $1 r0 *1 12.2,4.9 nmos4
M$1 8 4 1 1 nmos4 L=0.5U W=6U AS=12.3P AD=8.1P PS=16.1U PD=8.7U
* device instance $2 r0 *1 15.4,4.9 nmos4
M$2 6 5 8 1 nmos4 L=0.5U W=6U AS=8.1P AD=14.7P PS=8.7U PD=16.9U
* device instance $3 r0 *1 3.4,4.9 nmos4
M$3 7 2 1 1 nmos4 L=0.5U W=6U AS=14.7P AD=8.1P PS=16.9U PD=8.7U
* device instance $4 r0 *1 6.6,4.9 nmos4
M$4 6 3 7 1 nmos4 L=0.5U W=6U AS=8.1P AD=12.3P PS=8.7U PD=16.1U
* device instance $5 r0 *1 12.2,21.1 pmos4
M$5 6 4 10 9 pmos4 L=0.5U W=6U AS=12.3P AD=8.1P PS=16.1U PD=8.7U
* device instance $6 r0 *1 15.4,21.1 pmos4
M$6 10 5 6 9 pmos4 L=0.5U W=6U AS=8.1P AD=14.7P PS=8.7U PD=16.9U
* device instance $7 r0 *1 3.4,21.1 pmos4
M$7 10 2 9 9 pmos4 L=0.5U W=6U AS=14.7P AD=8.1P PS=16.9U PD=8.7U
* device instance $8 r0 *1 6.6,21.1 pmos4
M$8 9 3 10 9 pmos4 L=0.5U W=6U AS=8.1P AD=12.3P PS=8.7U PD=16.1U
.ENDS AOI22X1
