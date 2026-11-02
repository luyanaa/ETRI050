* ETRI 0.5um extracted netlist

* cell DFFSRX1
* pin VSS
* pin S
* pin CLK
* pin Q
* pin D
* pin R
* pin VDD
.SUBCKT DFFSRX1 1 3 4 11 24 25 26
* net 1 VSS
* net 3 S
* net 4 CLK
* net 11 Q
* net 24 D
* net 25 R
* net 26 VDD
* device instance $1 r0 *1 86,4.9 nmos4
M$1 14 25 1 1 nmos4 L=0.5U W=6U AS=11.1P AD=8.1P PS=15.7U PD=8.7U
* device instance $2 r0 *1 89.2,4.9 nmos4
M$2 13 11 14 1 nmos4 L=0.5U W=6U AS=8.1P AD=8.1P PS=8.7U PD=8.7U
* device instance $3 r0 *1 92.4,4.9 nmos4
M$3 12 10 13 1 nmos4 L=0.5U W=6U AS=8.1P AD=35.1P PS=8.7U PD=23.7U
* device instance $4 r0 *1 70,4.9 nmos4
M$4 17 3 1 1 nmos4 L=0.5U W=6U AS=11.1P AD=8.1P PS=15.7U PD=8.7U
* device instance $5 r0 *1 73.2,4.9 nmos4
M$5 16 12 17 1 nmos4 L=0.5U W=6U AS=8.1P AD=8.1P PS=8.7U PD=8.7U
* device instance $6 r0 *1 76.4,4.9 nmos4
M$6 11 9 16 1 nmos4 L=0.5U W=6U AS=8.1P AD=35.1P PS=8.7U PD=23.7U
* device instance $7 r0 *1 61.1,4.9 nmos4
M$7 19 9 10 1 nmos4 L=0.5U W=6U AS=16.5P AD=6.3P PS=17.5U PD=8.1U
* device instance $8 r0 *1 63.7,4.9 nmos4
M$8 1 4 19 1 nmos4 L=0.5U W=6U AS=6.3P AD=16.5P PS=8.1U PD=17.5U
* device instance $9 r0 *1 25.3,4.9 nmos4
M$9 20 6 8 1 nmos4 L=0.5U W=6U AS=16.5P AD=6.3P PS=17.5U PD=8.1U
* device instance $10 r0 *1 27.9,4.9 nmos4
M$10 1 2 20 1 nmos4 L=0.5U W=6U AS=6.3P AD=16.5P PS=8.1U PD=17.5U
* device instance $11 r0 *1 9.9,4.9 nmos4
M$11 15 24 6 1 nmos4 L=0.5U W=6U AS=16.5P AD=6.3P PS=17.5U PD=8.1U
* device instance $12 r0 *1 12.5,4.9 nmos4
M$12 1 5 15 1 nmos4 L=0.5U W=6U AS=6.3P AD=8.1P PS=8.1U PD=8.7U
* device instance $13 r0 *1 15.7,4.9 nmos4
M$13 18 5 1 1 nmos4 L=0.5U W=6U AS=8.1P AD=6.3P PS=8.7U PD=8.1U
* device instance $14 r0 *1 18.3,4.9 nmos4
M$14 7 6 18 1 nmos4 L=0.5U W=6U AS=6.3P AD=16.5P PS=8.1U PD=17.5U
* device instance $15 r0 *1 34.9,4.9 nmos4
M$15 23 7 2 1 nmos4 L=0.5U W=6U AS=16.5P AD=6.3P PS=17.5U PD=8.1U
* device instance $16 r0 *1 37.5,4.9 nmos4
M$16 1 8 23 1 nmos4 L=0.5U W=6U AS=6.3P AD=16.5P PS=8.1U PD=17.5U
* device instance $17 r0 *1 3.2,3.4 nmos4
M$17 5 4 1 1 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $18 r0 *1 44.4,4.9 nmos4
M$18 22 25 1 1 nmos4 L=0.5U W=6U AS=11.1P AD=8.1P PS=15.7U PD=8.7U
* device instance $19 r0 *1 47.6,4.9 nmos4
M$19 21 4 22 1 nmos4 L=0.5U W=6U AS=8.1P AD=8.1P PS=8.7U PD=8.7U
* device instance $20 r0 *1 50.8,4.9 nmos4
M$20 9 8 21 1 nmos4 L=0.5U W=6U AS=8.1P AD=35.1P PS=8.7U PD=23.7U
* device instance $21 r0 *1 86,21.1 pmos4
M$21 12 25 26 26 pmos4 L=0.5U W=6U AS=11.1P AD=8.1P PS=15.7U PD=8.7U
* device instance $22 r0 *1 89.2,21.1 pmos4
M$22 26 11 12 26 pmos4 L=0.5U W=6U AS=8.1P AD=8.1P PS=8.7U PD=8.7U
* device instance $23 r0 *1 92.4,21.1 pmos4
M$23 12 10 26 26 pmos4 L=0.5U W=6U AS=8.1P AD=35.1P PS=8.7U PD=23.7U
* device instance $24 r0 *1 70,21.1 pmos4
M$24 11 3 26 26 pmos4 L=0.5U W=6U AS=11.1P AD=8.1P PS=15.7U PD=8.7U
* device instance $25 r0 *1 73.2,21.1 pmos4
M$25 26 12 11 26 pmos4 L=0.5U W=6U AS=8.1P AD=8.1P PS=8.7U PD=8.7U
* device instance $26 r0 *1 76.4,21.1 pmos4
M$26 11 9 26 26 pmos4 L=0.5U W=6U AS=8.1P AD=35.1P PS=8.7U PD=23.7U
* device instance $27 r0 *1 61.1,21.1 pmos4
M$27 10 9 26 26 pmos4 L=0.5U W=6U AS=15.3P AD=6.3P PS=17.1U PD=8.1U
* device instance $28 r0 *1 63.7,21.1 pmos4
M$28 26 4 10 26 pmos4 L=0.5U W=6U AS=6.3P AD=15.3P PS=8.1U PD=17.1U
* device instance $29 r0 *1 3.2,21.1 pmos4
M$29 5 4 26 26 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
* device instance $30 r0 *1 9.9,21.1 pmos4
M$30 6 24 26 26 pmos4 L=0.5U W=6U AS=15.3P AD=6.3P PS=17.1U PD=8.1U
* device instance $31 r0 *1 12.5,21.1 pmos4
M$31 26 5 6 26 pmos4 L=0.5U W=6U AS=6.3P AD=8.1P PS=8.1U PD=8.7U
* device instance $32 r0 *1 15.7,21.1 pmos4
M$32 7 5 26 26 pmos4 L=0.5U W=6U AS=8.1P AD=6.3P PS=8.7U PD=8.1U
* device instance $33 r0 *1 18.3,21.1 pmos4
M$33 26 6 7 26 pmos4 L=0.5U W=6U AS=6.3P AD=15.3P PS=8.1U PD=17.1U
* device instance $34 r0 *1 44.4,21.1 pmos4
M$34 9 25 26 26 pmos4 L=0.5U W=6U AS=11.1P AD=8.1P PS=15.7U PD=8.7U
* device instance $35 r0 *1 47.6,21.1 pmos4
M$35 26 4 9 26 pmos4 L=0.5U W=6U AS=8.1P AD=8.1P PS=8.7U PD=8.7U
* device instance $36 r0 *1 50.8,21.1 pmos4
M$36 9 8 26 26 pmos4 L=0.5U W=6U AS=8.1P AD=35.1P PS=8.7U PD=23.7U
* device instance $37 r0 *1 34.9,21.1 pmos4
M$37 2 7 26 26 pmos4 L=0.5U W=6U AS=15.3P AD=6.3P PS=17.1U PD=8.1U
* device instance $38 r0 *1 37.5,21.1 pmos4
M$38 26 8 2 26 pmos4 L=0.5U W=6U AS=6.3P AD=15.3P PS=8.1U PD=17.1U
* device instance $39 r0 *1 25.3,21.1 pmos4
M$39 8 6 26 26 pmos4 L=0.5U W=6U AS=15.3P AD=6.3P PS=17.1U PD=8.1U
* device instance $40 r0 *1 27.9,21.1 pmos4
M$40 26 2 8 26 pmos4 L=0.5U W=6U AS=6.3P AD=15.3P PS=8.1U PD=17.1U
.ENDS DFFSRX1
