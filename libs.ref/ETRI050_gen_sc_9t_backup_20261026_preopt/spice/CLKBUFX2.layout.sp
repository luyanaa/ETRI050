* ETRI 0.5um extracted netlist

* cell CLKBUFX2
* pin VSS
* pin Y
* pin A
* pin VDD
.SUBCKT CLKBUFX2 1 5 6 7
* net 1 VSS
* net 5 Y
* net 6 A
* net 7 VDD
* device instance $1 r0 *1 3.2,3.4 nmos4
M$1 2 6 1 1 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $2 r0 *1 9.6,3.4 nmos4
M$2 3 2 1 1 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $3 r0 *1 16,3.4 nmos4
M$3 4 3 1 1 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $4 r0 *1 22.4,3.4 nmos4
M$4 5 4 1 1 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $5 r0 *1 3.2,21.1 pmos4
M$5 2 6 7 7 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
* device instance $6 r0 *1 9.6,21.1 pmos4
M$6 3 2 7 7 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
* device instance $7 r0 *1 16,21.1 pmos4
M$7 4 3 7 7 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
* device instance $8 r0 *1 22.4,21.1 pmos4
M$8 5 4 7 7 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
.ENDS CLKBUFX2
