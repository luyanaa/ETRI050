* ETRI 0.5um extracted netlist

* cell CLKBUFX4
* pin VSS
* pin Y
* pin VDD
* pin A
.SUBCKT CLKBUFX4 1 3 4 5
* net 1 VSS
* net 3 Y
* net 4 VDD
* net 5 A
* device instance $1 r0 *1 12.2,3.4 nmos4
M$1 3 2 1 1 nmos4 L=0.5U W=3U AS=5.55P AD=3.15P PS=9.7U PD=5.1U
* device instance $2 r0 *1 14.8,3.4 nmos4
M$2 1 2 3 1 nmos4 L=0.5U W=3U AS=3.15P AD=3.15P PS=5.1U PD=5.1U
* device instance $3 r0 *1 17.4,3.4 nmos4
M$3 3 2 1 1 nmos4 L=0.5U W=3U AS=3.15P AD=3.15P PS=5.1U PD=5.1U
* device instance $4 r0 *1 20,3.4 nmos4
M$4 1 2 3 1 nmos4 L=0.5U W=3U AS=3.15P AD=6.75P PS=5.1U PD=10.5U
* device instance $5 r0 *1 2.6,3.4 nmos4
M$5 2 5 1 1 nmos4 L=0.5U W=3U AS=5.55P AD=3.15P PS=9.7U PD=5.1U
* device instance $6 r0 *1 5.2,3.4 nmos4
M$6 1 5 2 1 nmos4 L=0.5U W=3U AS=3.15P AD=6.75P PS=5.1U PD=10.5U
* device instance $7 r0 *1 12.2,21.1 pmos4
M$7 3 2 4 4 pmos4 L=0.5U W=6U AS=11.1P AD=6.3P PS=15.7U PD=8.1U
* device instance $8 r0 *1 14.8,21.1 pmos4
M$8 4 2 3 4 pmos4 L=0.5U W=6U AS=6.3P AD=6.3P PS=8.1U PD=8.1U
* device instance $9 r0 *1 17.4,21.1 pmos4
M$9 3 2 4 4 pmos4 L=0.5U W=6U AS=6.3P AD=6.3P PS=8.1U PD=8.1U
* device instance $10 r0 *1 20,21.1 pmos4
M$10 4 2 3 4 pmos4 L=0.5U W=6U AS=6.3P AD=13.5P PS=8.1U PD=16.5U
* device instance $11 r0 *1 2.6,21.1 pmos4
M$11 2 5 4 4 pmos4 L=0.5U W=6U AS=11.1P AD=6.3P PS=15.7U PD=8.1U
* device instance $12 r0 *1 5.2,21.1 pmos4
M$12 4 5 2 4 pmos4 L=0.5U W=6U AS=6.3P AD=13.5P PS=8.1U PD=16.5U
.ENDS CLKBUFX4
