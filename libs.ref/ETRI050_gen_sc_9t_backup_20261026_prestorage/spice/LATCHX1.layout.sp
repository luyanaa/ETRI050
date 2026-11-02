* ETRI 0.5um extracted netlist

* cell LATCHX1
* pin VSS
* pin Q
* pin EN
* pin D
* pin VDD
* pin ENB
.SUBCKT LATCHX1 1 6 13 14 15 16
* net 1 VSS
* net 6 Q
* net 13 EN
* net 14 D
* net 15 VDD
* net 16 ENB
* device instance $1 r0 *1 51.5,4.9 nmos4
M$1 8 5 2 1 nmos4 L=0.5U W=6U AS=16.5P AD=6.3P PS=17.5U PD=8.1U
* device instance $2 r0 *1 54.1,4.9 nmos4
M$2 1 6 8 1 nmos4 L=0.5U W=6U AS=6.3P AD=16.5P PS=8.1U PD=17.5U
* device instance $3 r0 *1 41.9,4.9 nmos4
M$3 11 4 6 1 nmos4 L=0.5U W=6U AS=16.5P AD=6.3P PS=17.5U PD=8.1U
* device instance $4 r0 *1 44.5,4.9 nmos4
M$4 1 2 11 1 nmos4 L=0.5U W=6U AS=6.3P AD=16.5P PS=8.1U PD=17.5U
* device instance $5 r0 *1 25.2,4.9 nmos4
M$5 10 3 1 1 nmos4 L=0.5U W=6U AS=11.1P AD=8.1P PS=15.7U PD=8.7U
* device instance $6 r0 *1 28.4,4.9 nmos4
M$6 12 13 10 1 nmos4 L=0.5U W=6U AS=8.1P AD=8.1P PS=8.7U PD=8.7U
* device instance $7 r0 *1 31.6,4.9 nmos4
M$7 5 4 12 1 nmos4 L=0.5U W=6U AS=8.1P AD=35.1P PS=8.7U PD=23.7U
* device instance $8 r0 *1 9.2,4.9 nmos4
M$8 7 3 1 1 nmos4 L=0.5U W=6U AS=11.1P AD=8.1P PS=15.7U PD=8.7U
* device instance $9 r0 *1 12.4,4.9 nmos4
M$9 9 13 7 1 nmos4 L=0.5U W=6U AS=8.1P AD=8.1P PS=8.7U PD=8.7U
* device instance $10 r0 *1 15.6,4.9 nmos4
M$10 4 14 9 1 nmos4 L=0.5U W=6U AS=8.1P AD=35.1P PS=8.7U PD=23.7U
* device instance $11 r0 *1 3.2,3.4 nmos4
M$11 3 16 1 1 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $12 r0 *1 51.5,21.1 pmos4
M$12 2 5 15 15 pmos4 L=0.5U W=6U AS=15.3P AD=6.3P PS=17.1U PD=8.1U
* device instance $13 r0 *1 54.1,21.1 pmos4
M$13 15 6 2 15 pmos4 L=0.5U W=6U AS=6.3P AD=15.3P PS=8.1U PD=17.1U
* device instance $14 r0 *1 41.9,21.1 pmos4
M$14 6 4 15 15 pmos4 L=0.5U W=6U AS=15.3P AD=6.3P PS=17.1U PD=8.1U
* device instance $15 r0 *1 44.5,21.1 pmos4
M$15 15 2 6 15 pmos4 L=0.5U W=6U AS=6.3P AD=15.3P PS=8.1U PD=17.1U
* device instance $16 r0 *1 25.2,21.1 pmos4
M$16 5 3 15 15 pmos4 L=0.5U W=6U AS=11.1P AD=8.1P PS=15.7U PD=8.7U
* device instance $17 r0 *1 28.4,21.1 pmos4
M$17 15 13 5 15 pmos4 L=0.5U W=6U AS=8.1P AD=8.1P PS=8.7U PD=8.7U
* device instance $18 r0 *1 31.6,21.1 pmos4
M$18 5 4 15 15 pmos4 L=0.5U W=6U AS=8.1P AD=35.1P PS=8.7U PD=23.7U
* device instance $19 r0 *1 9.2,21.1 pmos4
M$19 4 3 15 15 pmos4 L=0.5U W=6U AS=11.1P AD=8.1P PS=15.7U PD=8.7U
* device instance $20 r0 *1 12.4,21.1 pmos4
M$20 15 13 4 15 pmos4 L=0.5U W=6U AS=8.1P AD=8.1P PS=8.7U PD=8.7U
* device instance $21 r0 *1 15.6,21.1 pmos4
M$21 4 14 15 15 pmos4 L=0.5U W=6U AS=8.1P AD=35.1P PS=8.7U PD=23.7U
* device instance $22 r0 *1 3.2,21.1 pmos4
M$22 3 16 15 15 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
.ENDS LATCHX1
