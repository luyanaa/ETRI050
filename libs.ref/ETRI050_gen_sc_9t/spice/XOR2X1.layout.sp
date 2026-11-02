* ETRI 0.5um extracted netlist

* cell XOR2X1
* pin VSS
* pin B
* pin A
* pin Y
* pin VDD
.SUBCKT XOR2X1 1 2 3 5 7
* net 1 VSS
* net 2 B
* net 3 A
* net 5 Y
* net 7 VDD
* device instance $1 r0 *1 12.4,4.9 nmos4
M$1 6 2 1 1 nmos4 L=0.5U W=6U AS=11.1P AD=8.1P PS=15.7U PD=8.7U
* device instance $2 r0 *1 15.6,4.9 nmos4
M$2 5 3 6 1 nmos4 L=0.5U W=6U AS=8.1P AD=13.8P PS=8.7U PD=16.6U
* device instance $3 r0 *1 21.85,3.4 nmos4
M$3 1 4 5 1 nmos4 L=0.5U W=3U AS=7.35P AD=8.4P PS=10.9U PD=11.6U
* device instance $4 r0 *1 3.5,3.4 nmos4
M$4 4 3 1 1 nmos4 L=0.5U W=3U AS=7.65P AD=3.15P PS=11.1U PD=5.1U
* device instance $5 r0 *1 6.1,3.4 nmos4
M$5 1 2 4 1 nmos4 L=0.5U W=3U AS=3.15P AD=7.65P PS=5.1U PD=11.1U
* device instance $6 r0 *1 21.85,19.6 pmos4
M$6 5 4 8 7 pmos4 L=0.5U W=9U AS=22.05P AD=25.2P PS=22.9U PD=23.6U
* device instance $7 r0 *1 12.4,19.6 pmos4
M$7 8 2 7 7 pmos4 L=0.5U W=9U AS=16.65P AD=12.15P PS=21.7U PD=11.7U
* device instance $8 r0 *1 15.6,19.6 pmos4
M$8 7 3 8 7 pmos4 L=0.5U W=9U AS=12.15P AD=20.7P PS=11.7U PD=22.6U
* device instance $9 r0 *1 3.5,19.6 pmos4
M$9 9 3 7 7 pmos4 L=0.5U W=9U AS=22.95P AD=9.45P PS=23.1U PD=11.1U
* device instance $10 r0 *1 6.1,19.6 pmos4
M$10 4 2 9 7 pmos4 L=0.5U W=9U AS=9.45P AD=22.95P PS=11.1U PD=23.1U
.ENDS XOR2X1
