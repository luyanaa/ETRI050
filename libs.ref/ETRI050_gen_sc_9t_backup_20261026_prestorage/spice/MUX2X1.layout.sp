* ETRI 0.5um extracted netlist

* cell MUX2X1
* pin VDD
* pin VSS
* pin S
* pin Y
* pin B
* pin A
.SUBCKT MUX2X1 1 2 3 4 5 7
* net 1 VDD
* net 2 VSS
* net 3 S
* net 4 Y
* net 5 B
* net 7 A
* device instance $1 r0 *1 5.2,3.4 nmos4
M$1 4 3 7 2 nmos4 L=0.5U W=3U AS=13.35P AD=8.25P PS=14.9U PD=8.5U
* device instance $2 r0 *1 11.2,3.4 nmos4
M$2 5 6 4 2 nmos4 L=0.5U W=3U AS=8.25P AD=11.55P PS=8.5U PD=13.7U
* device instance $3 r0 *1 5.2,21.1 pmos4
M$3 4 6 7 1 pmos4 L=0.5U W=6U AS=26.7P AD=16.5P PS=20.9U PD=11.5U
* device instance $4 r0 *1 11.2,21.1 pmos4
M$4 5 3 4 1 pmos4 L=0.5U W=6U AS=16.5P AD=23.1P PS=11.5U PD=19.7U
* device instance $5 r0 *1 19.2,3.4 nmos4
M$5 6 3 2 2 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $6 r0 *1 19.2,21.1 pmos4
M$6 6 3 1 1 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
.ENDS MUX2X1
