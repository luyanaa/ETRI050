* ETRI 0.5um extracted netlist

* cell LATCHSRX1
* pin VSS
* pin D
* pin Q
* pin SB
* pin RB
* pin EN
* pin VDD
.SUBCKT LATCHSRX1 1 4 6 7 8 11 12
* net 1 VSS
* net 4 D
* net 6 Q
* net 7 SB
* net 8 RB
* net 11 EN
* net 12 VDD
* device instance $1 r0 *1 10,3.4 nmos4
M$1 5 11 4 1 nmos4 L=0.5U W=3U AS=8.25P AD=5.25P PS=11.5U PD=6.5U
* device instance $2 r0 *1 14,3.4 nmos4
M$2 6 3 5 1 nmos4 L=0.5U W=3U AS=5.25P AD=5.475P PS=6.5U PD=9.5U
* device instance $3 r0 *1 18,4.9 nmos4
M$3 10 2 6 1 nmos4 L=0.5U W=6U AS=5.475P AD=10.5P PS=9.5U PD=9.5U
* device instance $4 r0 *1 22,4.9 nmos4
M$4 1 7 10 1 nmos4 L=0.5U W=6U AS=10.5P AD=18P PS=9.5U PD=12U
* device instance $5 r0 *1 28.5,4.9 nmos4
M$5 9 8 1 1 nmos4 L=0.5U W=6U AS=18P AD=10.5P PS=12U PD=9.5U
* device instance $6 r0 *1 32.5,4.9 nmos4
M$6 2 5 9 1 nmos4 L=0.5U W=6U AS=10.5P AD=19.5P PS=9.5U PD=18.5U
* device instance $7 r0 *1 3.2,3.4 nmos4
M$7 3 11 1 1 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $8 r0 *1 28.5,21.3 pmos4
M$8 2 8 12 12 pmos4 L=0.5U W=6U AS=16.5P AD=10.5P PS=17.5U PD=9.5U
* device instance $9 r0 *1 32.5,21.3 pmos4
M$9 12 5 2 12 pmos4 L=0.5U W=6U AS=10.5P AD=19.5P PS=9.5U PD=18.5U
* device instance $10 r0 *1 10,21.3 pmos4
M$10 5 3 4 12 pmos4 L=0.5U W=6U AS=16.5P AD=10.5P PS=17.5U PD=9.5U
* device instance $11 r0 *1 14,21.3 pmos4
M$11 6 11 5 12 pmos4 L=0.5U W=6U AS=10.5P AD=10.5P PS=9.5U PD=9.5U
* device instance $12 r0 *1 18,21.3 pmos4
M$12 12 2 6 12 pmos4 L=0.5U W=6U AS=10.5P AD=10.5P PS=9.5U PD=9.5U
* device instance $13 r0 *1 22,21.3 pmos4
M$13 6 7 12 12 pmos4 L=0.5U W=6U AS=10.5P AD=13.5P PS=9.5U PD=16.5U
* device instance $14 r0 *1 3.2,21.1 pmos4
M$14 3 11 12 12 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
.ENDS LATCHSRX1
