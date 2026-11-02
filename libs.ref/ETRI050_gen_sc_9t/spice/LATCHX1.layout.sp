* ETRI 0.5um extracted netlist

* cell LATCHX1
* pin VSS
* pin EN
* pin D
* pin Q
* pin ENB
* pin VDD
.SUBCKT LATCHX1 1 2 6 8 9 12
* net 1 VSS
* net 2 EN
* net 6 D
* net 8 Q
* net 9 ENB
* net 12 VDD
* device instance $1 r0 *1 9.9,4.9 nmos4
M$1 10 4 5 1 nmos4 L=0.5U W=6U AS=16.5P AD=6.3P PS=17.5U PD=8.1U
* device instance $2 r0 *1 12.5,4.9 nmos4
M$2 1 2 10 1 nmos4 L=0.5U W=6U AS=6.3P AD=16.5P PS=8.1U PD=17.5U
* device instance $3 r0 *1 26,3.4 nmos4
M$3 7 3 6 1 nmos4 L=0.5U W=3U AS=8.25P AD=5.25P PS=11.5U PD=6.5U
* device instance $4 r0 *1 30,3.4 nmos4
M$4 8 5 7 1 nmos4 L=0.5U W=3U AS=5.25P AD=5.25P PS=6.5U PD=6.5U
* device instance $5 r0 *1 34,3.4 nmos4
M$5 1 11 8 1 nmos4 L=0.5U W=3U AS=5.25P AD=5.25P PS=6.5U PD=6.5U
* device instance $6 r0 *1 38,3.4 nmos4
M$6 11 7 1 1 nmos4 L=0.5U W=3U AS=5.25P AD=8.85P PS=6.5U PD=11.9U
* device instance $7 r0 *1 19.2,3.4 nmos4
M$7 3 5 1 1 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $8 r0 *1 3.2,3.4 nmos4
M$8 4 9 1 1 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $9 r0 *1 26,21.1 pmos4
M$9 7 5 6 12 pmos4 L=0.5U W=6U AS=16.5P AD=10.5P PS=17.5U PD=9.5U
* device instance $10 r0 *1 30,21.1 pmos4
M$10 8 3 7 12 pmos4 L=0.5U W=6U AS=10.5P AD=10.5P PS=9.5U PD=9.5U
* device instance $11 r0 *1 34,21.1 pmos4
M$11 12 11 8 12 pmos4 L=0.5U W=6U AS=10.5P AD=10.5P PS=9.5U PD=9.5U
* device instance $12 r0 *1 38,21.1 pmos4
M$12 11 7 12 12 pmos4 L=0.5U W=6U AS=10.5P AD=17.7P PS=9.5U PD=17.9U
* device instance $13 r0 *1 19.2,21.1 pmos4
M$13 3 5 12 12 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
* device instance $14 r0 *1 9.9,21.1 pmos4
M$14 5 4 12 12 pmos4 L=0.5U W=6U AS=15.3P AD=6.3P PS=17.1U PD=8.1U
* device instance $15 r0 *1 12.5,21.1 pmos4
M$15 12 2 5 12 pmos4 L=0.5U W=6U AS=6.3P AD=15.3P PS=8.1U PD=17.1U
* device instance $16 r0 *1 3.2,21.1 pmos4
M$16 4 9 12 12 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
.ENDS LATCHX1
