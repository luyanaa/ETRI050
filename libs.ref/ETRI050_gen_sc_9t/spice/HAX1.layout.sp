* ETRI 0.5um extracted netlist

* cell HAX1
* pin VSS
* pin B
* pin SUM
* pin CO
* pin A
* pin VDD
.SUBCKT HAX1 1 2 6 7 9 10
* net 1 VSS
* net 2 B
* net 6 SUM
* net 7 CO
* net 9 A
* net 10 VDD
* device instance $1 r0 *1 12.4,4.9 nmos4
M$1 4 2 1 1 nmos4 L=0.5U W=6U AS=11.1P AD=8.1P PS=15.7U PD=8.7U
* device instance $2 r0 *1 15.6,4.9 nmos4
M$2 1 9 4 1 nmos4 L=0.5U W=6U AS=8.1P AD=13.8P PS=8.7U PD=16.6U
* device instance $3 r0 *1 3.5,4.9 nmos4
M$3 8 9 3 1 nmos4 L=0.5U W=6U AS=16.5P AD=6.3P PS=17.5U PD=8.1U
* device instance $4 r0 *1 6.1,4.9 nmos4
M$4 1 2 8 1 nmos4 L=0.5U W=6U AS=6.3P AD=16.5P PS=8.1U PD=17.5U
* device instance $5 r0 *1 21.85,4.9 nmos4
M$5 5 3 4 1 nmos4 L=0.5U W=6U AS=14.7P AD=16.8P PS=16.9U PD=17.6U
* device instance $6 r0 *1 35.2,3.4 nmos4
M$6 7 3 1 1 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $7 r0 *1 28.8,3.4 nmos4
M$7 6 5 1 1 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $8 r0 *1 21.85,21.1 pmos4
M$8 5 3 10 10 pmos4 L=0.5U W=6U AS=14.7P AD=16.8P PS=16.9U PD=17.6U
* device instance $9 r0 *1 12.4,19.6 pmos4
M$9 11 2 10 10 pmos4 L=0.5U W=9U AS=16.65P AD=12.15P PS=21.7U PD=11.7U
* device instance $10 r0 *1 15.6,19.6 pmos4
M$10 5 9 11 10 pmos4 L=0.5U W=9U AS=12.15P AD=20.7P PS=11.7U PD=22.6U
* device instance $11 r0 *1 28.8,21.1 pmos4
M$11 6 5 10 10 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
* device instance $12 r0 *1 35.2,21.1 pmos4
M$12 7 3 10 10 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
* device instance $13 r0 *1 3.5,21.1 pmos4
M$13 3 9 10 10 pmos4 L=0.5U W=6U AS=15.3P AD=6.3P PS=17.1U PD=8.1U
* device instance $14 r0 *1 6.1,21.1 pmos4
M$14 10 2 3 10 pmos4 L=0.5U W=6U AS=6.3P AD=15.3P PS=8.1U PD=17.1U
.ENDS HAX1
