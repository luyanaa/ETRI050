* ETRI 0.5um extracted netlist

* cell NAND2X1
* pin VDD
* pin VSS
* pin A
* pin B
* pin Y
.SUBCKT NAND2X1 1 2 3 4 5
* net 1 VDD
* net 2 VSS
* net 3 A
* net 4 B
* net 5 Y
* device instance $1 r0 *1 3.5,4.9 nmos4
M$1 6 3 5 2 nmos4 L=0.5U W=6U AS=16.5P AD=6.3P PS=17.5U PD=8.1U
* device instance $2 r0 *1 6.1,4.9 nmos4
M$2 2 4 6 2 nmos4 L=0.5U W=6U AS=6.3P AD=16.5P PS=8.1U PD=17.5U
* device instance $3 r0 *1 3.5,21.1 pmos4
M$3 5 3 1 1 pmos4 L=0.5U W=6U AS=15.3P AD=6.3P PS=17.1U PD=8.1U
* device instance $4 r0 *1 6.1,21.1 pmos4
M$4 1 4 5 1 pmos4 L=0.5U W=6U AS=6.3P AD=15.3P PS=8.1U PD=17.1U
.ENDS NAND2X1
