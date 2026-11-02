* ETRI 0.5um extracted netlist

* cell INVX8
* pin VSS
* pin A
* pin VDD
* pin Y
.SUBCKT INVX8 1 2 3 4
* net 1 VSS
* net 2 A
* net 3 VDD
* net 4 Y
* device instance $1 r0 *1 2.6,3.4 nmos4
M$1 4 2 1 1 nmos4 L=0.5U W=3U AS=5.55P AD=3.15P PS=9.7U PD=5.1U
* device instance $2 r0 *1 5.2,3.4 nmos4
M$2 1 2 4 1 nmos4 L=0.5U W=3U AS=3.15P AD=3.15P PS=5.1U PD=5.1U
* device instance $3 r0 *1 7.8,3.4 nmos4
M$3 4 2 1 1 nmos4 L=0.5U W=3U AS=3.15P AD=3.15P PS=5.1U PD=5.1U
* device instance $4 r0 *1 10.4,3.4 nmos4
M$4 1 2 4 1 nmos4 L=0.5U W=3U AS=3.15P AD=3.15P PS=5.1U PD=5.1U
* device instance $5 r0 *1 13,3.4 nmos4
M$5 4 2 1 1 nmos4 L=0.5U W=3U AS=3.15P AD=3.15P PS=5.1U PD=5.1U
* device instance $6 r0 *1 15.6,3.4 nmos4
M$6 1 2 4 1 nmos4 L=0.5U W=3U AS=3.15P AD=3.15P PS=5.1U PD=5.1U
* device instance $7 r0 *1 18.2,3.4 nmos4
M$7 4 2 1 1 nmos4 L=0.5U W=3U AS=3.15P AD=3.15P PS=5.1U PD=5.1U
* device instance $8 r0 *1 20.8,3.4 nmos4
M$8 1 2 4 1 nmos4 L=0.5U W=3U AS=3.15P AD=6.75P PS=5.1U PD=10.5U
* device instance $9 r0 *1 2.6,21.1 pmos4
M$9 4 2 3 3 pmos4 L=0.5U W=6U AS=11.1P AD=6.3P PS=15.7U PD=8.1U
* device instance $10 r0 *1 5.2,21.1 pmos4
M$10 3 2 4 3 pmos4 L=0.5U W=6U AS=6.3P AD=6.3P PS=8.1U PD=8.1U
* device instance $11 r0 *1 7.8,21.1 pmos4
M$11 4 2 3 3 pmos4 L=0.5U W=6U AS=6.3P AD=6.3P PS=8.1U PD=8.1U
* device instance $12 r0 *1 10.4,21.1 pmos4
M$12 3 2 4 3 pmos4 L=0.5U W=6U AS=6.3P AD=6.3P PS=8.1U PD=8.1U
* device instance $13 r0 *1 13,21.1 pmos4
M$13 4 2 3 3 pmos4 L=0.5U W=6U AS=6.3P AD=6.3P PS=8.1U PD=8.1U
* device instance $14 r0 *1 15.6,21.1 pmos4
M$14 3 2 4 3 pmos4 L=0.5U W=6U AS=6.3P AD=6.3P PS=8.1U PD=8.1U
* device instance $15 r0 *1 18.2,21.1 pmos4
M$15 4 2 3 3 pmos4 L=0.5U W=6U AS=6.3P AD=6.3P PS=8.1U PD=8.1U
* device instance $16 r0 *1 20.8,21.1 pmos4
M$16 3 2 4 3 pmos4 L=0.5U W=6U AS=6.3P AD=13.5P PS=8.1U PD=16.5U
.ENDS INVX8
