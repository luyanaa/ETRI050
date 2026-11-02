* ETRI 0.5um extracted netlist

* cell LATCHNAND1
* pin VSS
* pin D
* pin Q
* pin EN
* pin VDD
.SUBCKT LATCHNAND1 1 3 5 6 8
* net 1 VSS
* net 3 D
* net 5 Q
* net 6 EN
* net 8 VDD
* device instance $1 r0 *1 10,3.4 nmos4
M$1 4 6 3 1 nmos4 L=0.5U W=3U AS=8.25P AD=5.25P PS=11.5U PD=6.5U
* device instance $2 r0 *1 14,3.4 nmos4
M$2 5 2 4 1 nmos4 L=0.5U W=3U AS=5.25P AD=5.25P PS=6.5U PD=6.5U
* device instance $3 r0 *1 18,3.4 nmos4
M$3 1 7 5 1 nmos4 L=0.5U W=3U AS=5.25P AD=5.25P PS=6.5U PD=6.5U
* device instance $4 r0 *1 22,3.4 nmos4
M$4 7 4 1 1 nmos4 L=0.5U W=3U AS=5.25P AD=8.85P PS=6.5U PD=11.9U
* device instance $5 r0 *1 3.2,3.4 nmos4
M$5 2 6 1 1 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $6 r0 *1 10,21.1 pmos4
M$6 4 2 3 8 pmos4 L=0.5U W=6U AS=16.5P AD=10.5P PS=17.5U PD=9.5U
* device instance $7 r0 *1 14,21.1 pmos4
M$7 5 6 4 8 pmos4 L=0.5U W=6U AS=10.5P AD=10.5P PS=9.5U PD=9.5U
* device instance $8 r0 *1 18,21.1 pmos4
M$8 8 7 5 8 pmos4 L=0.5U W=6U AS=10.5P AD=10.5P PS=9.5U PD=9.5U
* device instance $9 r0 *1 22,21.1 pmos4
M$9 7 4 8 8 pmos4 L=0.5U W=6U AS=10.5P AD=17.7P PS=9.5U PD=17.9U
* device instance $10 r0 *1 3.2,21.1 pmos4
M$10 2 6 8 8 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
.ENDS LATCHNAND1
