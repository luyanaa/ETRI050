* ETRI 0.5um extracted netlist

* cell NOR3X1
* pin VDD
* pin VSS
* pin Y
* pin C
* pin B
* pin A
.SUBCKT NOR3X1 1 2 3 4 5 6
* net 1 VDD
* net 2 VSS
* net 3 Y
* net 4 C
* net 5 B
* net 6 A
* device instance $1 r0 *1 2.8,4.9 nmos4
M$1 3 4 2 2 nmos4 L=0.5U W=6U AS=11.1P AD=8.1P PS=15.7U PD=8.7U
* device instance $2 r0 *1 6,4.9 nmos4
M$2 2 5 3 2 nmos4 L=0.5U W=6U AS=8.1P AD=8.1P PS=8.7U PD=8.7U
* device instance $3 r0 *1 9.2,4.9 nmos4
M$3 3 6 2 2 nmos4 L=0.5U W=6U AS=8.1P AD=35.1P PS=8.7U PD=23.7U
* device instance $4 r0 *1 2.8,21.1 pmos4
M$4 7 4 1 1 pmos4 L=0.5U W=6U AS=11.1P AD=8.1P PS=15.7U PD=8.7U
* device instance $5 r0 *1 6,21.1 pmos4
M$5 8 5 7 1 pmos4 L=0.5U W=6U AS=8.1P AD=8.1P PS=8.7U PD=8.7U
* device instance $6 r0 *1 9.2,21.1 pmos4
M$6 3 6 8 1 pmos4 L=0.5U W=6U AS=8.1P AD=35.1P PS=8.7U PD=23.7U
.ENDS NOR3X1
