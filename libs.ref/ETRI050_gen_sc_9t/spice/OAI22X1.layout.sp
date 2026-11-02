* ETRI 0.5um extracted netlist

* cell OAI22X1
* pin VDD
* pin VSS
* pin Y
* pin A
* pin B
* pin C
* pin D
.SUBCKT OAI22X1 1 2 3 4 5 6 7
* net 1 VDD
* net 2 VSS
* net 3 Y
* net 4 A
* net 5 B
* net 6 C
* net 7 D
* device instance $1 r0 *1 12.2,4.9 nmos4
M$1 2 6 8 2 nmos4 L=0.5U W=6U AS=12.3P AD=8.1P PS=16.1U PD=8.7U
* device instance $2 r0 *1 15.4,4.9 nmos4
M$2 8 7 2 2 nmos4 L=0.5U W=6U AS=8.1P AD=14.7P PS=8.7U PD=16.9U
* device instance $3 r0 *1 3.4,4.9 nmos4
M$3 8 4 3 2 nmos4 L=0.5U W=6U AS=14.7P AD=8.1P PS=16.9U PD=8.7U
* device instance $4 r0 *1 6.6,4.9 nmos4
M$4 3 5 8 2 nmos4 L=0.5U W=6U AS=8.1P AD=12.3P PS=8.7U PD=16.1U
* device instance $5 r0 *1 3.4,21.1 pmos4
M$5 10 4 1 1 pmos4 L=0.5U W=6U AS=14.7P AD=8.1P PS=16.9U PD=8.7U
* device instance $6 r0 *1 6.6,21.1 pmos4
M$6 3 5 10 1 pmos4 L=0.5U W=6U AS=8.1P AD=15.3P PS=8.7U PD=11.1U
* device instance $7 r0 *1 12.2,21.1 pmos4
M$7 9 6 3 1 pmos4 L=0.5U W=6U AS=15.3P AD=8.1P PS=11.1U PD=8.7U
* device instance $8 r0 *1 15.4,21.1 pmos4
M$8 1 7 9 1 pmos4 L=0.5U W=6U AS=8.1P AD=13.5P PS=8.7U PD=16.5U
.ENDS OAI22X1
