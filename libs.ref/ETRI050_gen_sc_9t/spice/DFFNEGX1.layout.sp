* ETRI 0.5um extracted netlist

* cell DFFNEGX1
* pin VSS
* pin Q
* pin D
* pin CLK
* pin VDD
.SUBCKT DFFNEGX1 1 3 5 10 11
* net 1 VSS
* net 3 Q
* net 5 D
* net 10 CLK
* net 11 VDD
* device instance $1 r0 *1 10,3.4 nmos4
M$1 6 10 5 1 nmos4 L=0.5U W=3U AS=8.25P AD=5.25P PS=11.5U PD=6.5U
* device instance $2 r0 *1 14,3.4 nmos4
M$2 7 4 6 1 nmos4 L=0.5U W=3U AS=5.25P AD=5.25P PS=6.5U PD=6.5U
* device instance $3 r0 *1 18,3.4 nmos4
M$3 1 2 7 1 nmos4 L=0.5U W=3U AS=5.25P AD=5.25P PS=6.5U PD=6.5U
* device instance $4 r0 *1 22,3.4 nmos4
M$4 2 6 1 1 nmos4 L=0.5U W=3U AS=5.25P AD=5.25P PS=6.5U PD=6.5U
* device instance $5 r0 *1 26,3.4 nmos4
M$5 8 4 2 1 nmos4 L=0.5U W=3U AS=5.25P AD=5.25P PS=6.5U PD=6.5U
* device instance $6 r0 *1 30,3.4 nmos4
M$6 9 10 8 1 nmos4 L=0.5U W=3U AS=5.25P AD=5.25P PS=6.5U PD=6.5U
* device instance $7 r0 *1 34,3.4 nmos4
M$7 1 3 9 1 nmos4 L=0.5U W=3U AS=5.25P AD=5.25P PS=6.5U PD=6.5U
* device instance $8 r0 *1 38,3.4 nmos4
M$8 3 8 1 1 nmos4 L=0.5U W=3U AS=5.25P AD=8.85P PS=6.5U PD=11.9U
* device instance $9 r0 *1 3.2,3.4 nmos4
M$9 4 10 1 1 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $10 r0 *1 10,21.1 pmos4
M$10 6 4 5 11 pmos4 L=0.5U W=6U AS=16.5P AD=10.5P PS=17.5U PD=9.5U
* device instance $11 r0 *1 14,21.1 pmos4
M$11 7 10 6 11 pmos4 L=0.5U W=6U AS=10.5P AD=10.5P PS=9.5U PD=9.5U
* device instance $12 r0 *1 18,21.1 pmos4
M$12 11 2 7 11 pmos4 L=0.5U W=6U AS=10.5P AD=10.5P PS=9.5U PD=9.5U
* device instance $13 r0 *1 22,21.1 pmos4
M$13 2 6 11 11 pmos4 L=0.5U W=6U AS=10.5P AD=10.5P PS=9.5U PD=9.5U
* device instance $14 r0 *1 26,21.1 pmos4
M$14 8 10 2 11 pmos4 L=0.5U W=6U AS=10.5P AD=10.5P PS=9.5U PD=9.5U
* device instance $15 r0 *1 30,21.1 pmos4
M$15 9 4 8 11 pmos4 L=0.5U W=6U AS=10.5P AD=10.5P PS=9.5U PD=9.5U
* device instance $16 r0 *1 34,21.1 pmos4
M$16 11 3 9 11 pmos4 L=0.5U W=6U AS=10.5P AD=10.5P PS=9.5U PD=9.5U
* device instance $17 r0 *1 38,21.1 pmos4
M$17 3 8 11 11 pmos4 L=0.5U W=6U AS=10.5P AD=17.7P PS=9.5U PD=17.9U
* device instance $18 r0 *1 3.2,21.1 pmos4
M$18 4 10 11 11 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
.ENDS DFFNEGX1
