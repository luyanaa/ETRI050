* ETRI 0.5um extracted netlist

* cell DFFSRX1
* pin VSS
* pin D
* pin Q
* pin S
* pin R
* pin CLK
* pin VDD
.SUBCKT DFFSRX1 1 5 9 10 11 16 17
* net 1 VSS
* net 5 D
* net 9 Q
* net 10 S
* net 11 R
* net 16 CLK
* net 17 VDD
* device instance $1 r0 *1 40,3.4 nmos4
M$1 8 16 7 1 nmos4 L=0.5U W=3U AS=8.25P AD=5.25P PS=11.5U PD=6.5U
* device instance $2 r0 *1 44,3.4 nmos4
M$2 9 2 8 1 nmos4 L=0.5U W=3U AS=5.25P AD=5.475P PS=6.5U PD=9.5U
* device instance $3 r0 *1 48,4.9 nmos4
M$3 13 4 9 1 nmos4 L=0.5U W=6U AS=5.475P AD=10.5P PS=9.5U PD=9.5U
* device instance $4 r0 *1 52,4.9 nmos4
M$4 1 10 13 1 nmos4 L=0.5U W=6U AS=10.5P AD=18P PS=9.5U PD=12U
* device instance $5 r0 *1 58.5,4.9 nmos4
M$5 12 11 1 1 nmos4 L=0.5U W=6U AS=18P AD=10.5P PS=12U PD=9.5U
* device instance $6 r0 *1 62.5,4.9 nmos4
M$6 4 8 12 1 nmos4 L=0.5U W=6U AS=10.5P AD=19.5P PS=9.5U PD=18.5U
* device instance $7 r0 *1 10,3.4 nmos4
M$7 6 2 5 1 nmos4 L=0.5U W=3U AS=8.25P AD=5.25P PS=11.5U PD=6.5U
* device instance $8 r0 *1 14,3.4 nmos4
M$8 7 16 6 1 nmos4 L=0.5U W=3U AS=5.25P AD=5.475P PS=6.5U PD=9.5U
* device instance $9 r0 *1 18,4.9 nmos4
M$9 14 3 7 1 nmos4 L=0.5U W=6U AS=5.475P AD=10.5P PS=9.5U PD=9.5U
* device instance $10 r0 *1 22,4.9 nmos4
M$10 1 10 14 1 nmos4 L=0.5U W=6U AS=10.5P AD=18P PS=9.5U PD=12U
* device instance $11 r0 *1 28.5,4.9 nmos4
M$11 15 11 1 1 nmos4 L=0.5U W=6U AS=18P AD=10.5P PS=12U PD=9.5U
* device instance $12 r0 *1 32.5,4.9 nmos4
M$12 3 6 15 1 nmos4 L=0.5U W=6U AS=10.5P AD=19.5P PS=9.5U PD=18.5U
* device instance $13 r0 *1 3.2,3.4 nmos4
M$13 2 16 1 1 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $14 r0 *1 58.5,21.3 pmos4
M$14 4 11 17 17 pmos4 L=0.5U W=6U AS=16.5P AD=10.5P PS=17.5U PD=9.5U
* device instance $15 r0 *1 62.5,21.3 pmos4
M$15 17 8 4 17 pmos4 L=0.5U W=6U AS=10.5P AD=19.5P PS=9.5U PD=18.5U
* device instance $16 r0 *1 40,21.3 pmos4
M$16 8 2 7 17 pmos4 L=0.5U W=6U AS=16.5P AD=10.5P PS=17.5U PD=9.5U
* device instance $17 r0 *1 44,21.3 pmos4
M$17 9 16 8 17 pmos4 L=0.5U W=6U AS=10.5P AD=10.5P PS=9.5U PD=9.5U
* device instance $18 r0 *1 48,21.3 pmos4
M$18 17 4 9 17 pmos4 L=0.5U W=6U AS=10.5P AD=10.5P PS=9.5U PD=9.5U
* device instance $19 r0 *1 52,21.3 pmos4
M$19 9 10 17 17 pmos4 L=0.5U W=6U AS=10.5P AD=13.5P PS=9.5U PD=16.5U
* device instance $20 r0 *1 28.5,21.3 pmos4
M$20 3 11 17 17 pmos4 L=0.5U W=6U AS=16.5P AD=10.5P PS=17.5U PD=9.5U
* device instance $21 r0 *1 32.5,21.3 pmos4
M$21 17 6 3 17 pmos4 L=0.5U W=6U AS=10.5P AD=19.5P PS=9.5U PD=18.5U
* device instance $22 r0 *1 10,21.3 pmos4
M$22 6 16 5 17 pmos4 L=0.5U W=6U AS=16.5P AD=10.5P PS=17.5U PD=9.5U
* device instance $23 r0 *1 14,21.3 pmos4
M$23 7 2 6 17 pmos4 L=0.5U W=6U AS=10.5P AD=10.5P PS=9.5U PD=9.5U
* device instance $24 r0 *1 18,21.3 pmos4
M$24 17 3 7 17 pmos4 L=0.5U W=6U AS=10.5P AD=10.5P PS=9.5U PD=9.5U
* device instance $25 r0 *1 22,21.3 pmos4
M$25 7 10 17 17 pmos4 L=0.5U W=6U AS=10.5P AD=13.5P PS=9.5U PD=16.5U
* device instance $26 r0 *1 3.2,21.1 pmos4
M$26 2 16 17 17 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
.ENDS DFFSRX1
