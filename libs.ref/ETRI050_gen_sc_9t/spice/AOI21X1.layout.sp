* ETRI 0.5um extracted netlist

* cell AOI21X1
* pin VSS
* pin Y
* pin B
* pin A
* pin C
* pin VDD
.SUBCKT AOI21X1 1 2 4 5 6 7
* net 1 VSS
* net 2 Y
* net 4 B
* net 5 A
* net 6 C
* net 7 VDD
* device instance $1 r0 *1 2.8,4.9 nmos4
M$1 3 4 1 1 nmos4 L=0.5U W=6U AS=11.1P AD=8.1P PS=15.7U PD=8.7U
* device instance $2 r0 *1 6,4.9 nmos4
M$2 2 5 3 1 nmos4 L=0.5U W=6U AS=8.1P AD=13.8P PS=8.7U PD=16.6U
* device instance $3 r0 *1 12.25,3.4 nmos4
M$3 1 6 2 1 nmos4 L=0.5U W=3U AS=7.35P AD=8.4P PS=10.9U PD=11.6U
* device instance $4 r0 *1 12.25,19.6 pmos4
M$4 2 6 8 7 pmos4 L=0.5U W=9U AS=22.05P AD=25.2P PS=22.9U PD=23.6U
* device instance $5 r0 *1 2.8,19.6 pmos4
M$5 8 4 7 7 pmos4 L=0.5U W=9U AS=16.65P AD=12.15P PS=21.7U PD=11.7U
* device instance $6 r0 *1 6,19.6 pmos4
M$6 7 5 8 7 pmos4 L=0.5U W=9U AS=12.15P AD=20.7P PS=11.7U PD=22.6U
.ENDS AOI21X1
