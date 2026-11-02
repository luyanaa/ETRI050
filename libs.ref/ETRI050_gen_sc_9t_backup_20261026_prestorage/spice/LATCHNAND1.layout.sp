* ETRI 0.5um extracted netlist

* cell LATCHNAND1
* pin VSS
* pin D
* pin EN
* pin Q
* pin VDD
.SUBCKT LATCHNAND1 1 2 3 7 12
* net 1 VSS
* net 2 D
* net 3 EN
* net 7 Q
* net 12 VDD
* device instance $1 r0 *1 28.5,4.9 nmos4
M$1 8 6 4 1 nmos4 L=0.5U W=6U AS=16.5P AD=6.3P PS=17.5U PD=8.1U
* device instance $2 r0 *1 31.1,4.9 nmos4
M$2 1 7 8 1 nmos4 L=0.5U W=6U AS=6.3P AD=16.5P PS=8.1U PD=17.5U
* device instance $3 r0 *1 18.9,4.9 nmos4
M$3 11 5 7 1 nmos4 L=0.5U W=6U AS=16.5P AD=6.3P PS=17.5U PD=8.1U
* device instance $4 r0 *1 21.5,4.9 nmos4
M$4 1 4 11 1 nmos4 L=0.5U W=6U AS=6.3P AD=16.5P PS=8.1U PD=17.5U
* device instance $5 r0 *1 3.5,4.9 nmos4
M$5 9 2 5 1 nmos4 L=0.5U W=6U AS=16.5P AD=6.3P PS=17.5U PD=8.1U
* device instance $6 r0 *1 6.1,4.9 nmos4
M$6 1 3 9 1 nmos4 L=0.5U W=6U AS=6.3P AD=8.1P PS=8.1U PD=8.7U
* device instance $7 r0 *1 9.3,4.9 nmos4
M$7 10 3 1 1 nmos4 L=0.5U W=6U AS=8.1P AD=6.3P PS=8.7U PD=8.1U
* device instance $8 r0 *1 11.9,4.9 nmos4
M$8 6 5 10 1 nmos4 L=0.5U W=6U AS=6.3P AD=16.5P PS=8.1U PD=17.5U
* device instance $9 r0 *1 18.9,21.1 pmos4
M$9 7 5 12 12 pmos4 L=0.5U W=6U AS=15.3P AD=6.3P PS=17.1U PD=8.1U
* device instance $10 r0 *1 21.5,21.1 pmos4
M$10 12 4 7 12 pmos4 L=0.5U W=6U AS=6.3P AD=15.3P PS=8.1U PD=17.1U
* device instance $11 r0 *1 28.5,21.1 pmos4
M$11 4 6 12 12 pmos4 L=0.5U W=6U AS=15.3P AD=6.3P PS=17.1U PD=8.1U
* device instance $12 r0 *1 31.1,21.1 pmos4
M$12 12 7 4 12 pmos4 L=0.5U W=6U AS=6.3P AD=15.3P PS=8.1U PD=17.1U
* device instance $13 r0 *1 3.5,21.1 pmos4
M$13 5 2 12 12 pmos4 L=0.5U W=6U AS=15.3P AD=6.3P PS=17.1U PD=8.1U
* device instance $14 r0 *1 6.1,21.1 pmos4
M$14 12 3 5 12 pmos4 L=0.5U W=6U AS=6.3P AD=8.1P PS=8.1U PD=8.7U
* device instance $15 r0 *1 9.3,21.1 pmos4
M$15 6 3 12 12 pmos4 L=0.5U W=6U AS=8.1P AD=6.3P PS=8.7U PD=8.1U
* device instance $16 r0 *1 11.9,21.1 pmos4
M$16 12 5 6 12 pmos4 L=0.5U W=6U AS=6.3P AD=15.3P PS=8.1U PD=17.1U
.ENDS LATCHNAND1
