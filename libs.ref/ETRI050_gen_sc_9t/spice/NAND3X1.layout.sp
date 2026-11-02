* ETRI 0.5um extracted netlist

* cell NAND3X1
* pin VDD
* pin VSS
* pin B
* pin A
* pin Y
* pin C
.SUBCKT NAND3X1 1 2 3 4 5 6
* net 1 VDD
* net 2 VSS
* net 3 B
* net 4 A
* net 5 Y
* net 6 C
* device instance $1 r0 *1 2.8,4.9 nmos4
M$1 8 6 2 2 nmos4 L=0.5U W=6U AS=11.1P AD=8.1P PS=15.7U PD=8.7U
* device instance $2 r0 *1 6,4.9 nmos4
M$2 7 3 8 2 nmos4 L=0.5U W=6U AS=8.1P AD=8.1P PS=8.7U PD=8.7U
* device instance $3 r0 *1 9.2,4.9 nmos4
M$3 5 4 7 2 nmos4 L=0.5U W=6U AS=8.1P AD=35.1P PS=8.7U PD=23.7U
* device instance $4 r0 *1 2.8,21.1 pmos4
M$4 5 6 1 1 pmos4 L=0.5U W=6U AS=11.1P AD=8.1P PS=15.7U PD=8.7U
* device instance $5 r0 *1 6,21.1 pmos4
M$5 1 3 5 1 pmos4 L=0.5U W=6U AS=8.1P AD=8.1P PS=8.7U PD=8.7U
* device instance $6 r0 *1 9.2,21.1 pmos4
M$6 5 4 1 1 pmos4 L=0.5U W=6U AS=8.1P AD=35.1P PS=8.7U PD=23.7U
.ENDS NAND3X1
