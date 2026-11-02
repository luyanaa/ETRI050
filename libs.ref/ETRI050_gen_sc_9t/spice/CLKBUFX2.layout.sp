* ETRI 0.5um extracted netlist

* cell CLKBUFX2
* pin VDD
* pin A
* pin VSS
* pin Y
.SUBCKT CLKBUFX2 1 2 4 5
* net 1 VDD
* net 2 A
* net 4 VSS
* net 5 Y
* device instance $1 r0 *1 9,3.4 nmos4
M$1 5 3 4 4 nmos4 L=0.5U W=3U AS=5.55P AD=3.15P PS=9.7U PD=5.1U
* device instance $2 r0 *1 11.6,3.4 nmos4
M$2 4 3 5 4 nmos4 L=0.5U W=3U AS=3.15P AD=6.75P PS=5.1U PD=10.5U
* device instance $3 r0 *1 3.2,3.4 nmos4
M$3 3 2 4 4 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $4 r0 *1 9,21.1 pmos4
M$4 5 3 1 1 pmos4 L=0.5U W=6U AS=11.1P AD=6.3P PS=15.7U PD=8.1U
* device instance $5 r0 *1 11.6,21.1 pmos4
M$5 1 3 5 1 pmos4 L=0.5U W=6U AS=6.3P AD=13.5P PS=8.1U PD=16.5U
* device instance $6 r0 *1 3.2,21.1 pmos4
M$6 3 2 1 1 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
.ENDS CLKBUFX2
