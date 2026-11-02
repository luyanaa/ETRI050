* ETRI 0.5um extracted netlist

* cell FAX1
* pin VSS
* pin B
* pin A
* pin SUM
* pin CO
* pin C
* pin VDD
.SUBCKT FAX1 1 2 3 7 10 15 16
* net 1 VSS
* net 2 B
* net 3 A
* net 7 SUM
* net 10 CO
* net 15 C
* net 16 VDD
* device instance $1 r0 *1 69.8,4.9 nmos4
M$1 12 5 1 1 nmos4 L=0.5U W=6U AS=12.3P AD=8.1P PS=16.1U PD=8.7U
* device instance $2 r0 *1 73,4.9 nmos4
M$2 9 15 12 1 nmos4 L=0.5U W=6U AS=8.1P AD=14.7P PS=8.7U PD=16.9U
* device instance $3 r0 *1 61,4.9 nmos4
M$3 13 8 1 1 nmos4 L=0.5U W=6U AS=14.7P AD=8.1P PS=16.9U PD=8.7U
* device instance $4 r0 *1 64.2,4.9 nmos4
M$4 9 3 13 1 nmos4 L=0.5U W=6U AS=8.1P AD=12.3P PS=8.7U PD=16.1U
* device instance $5 r0 *1 3.5,3.4 nmos4
M$5 4 3 1 1 nmos4 L=0.5U W=3U AS=7.65P AD=3.15P PS=11.1U PD=5.1U
* device instance $6 r0 *1 6.1,3.4 nmos4
M$6 1 2 4 1 nmos4 L=0.5U W=3U AS=3.15P AD=7.65P PS=5.1U PD=11.1U
* device instance $7 r0 *1 12.4,4.9 nmos4
M$7 11 2 1 1 nmos4 L=0.5U W=6U AS=11.1P AD=8.1P PS=15.7U PD=8.7U
* device instance $8 r0 *1 15.6,4.9 nmos4
M$8 5 3 11 1 nmos4 L=0.5U W=6U AS=8.1P AD=13.8P PS=8.7U PD=16.6U
* device instance $9 r0 *1 21.85,3.4 nmos4
M$9 1 4 5 1 nmos4 L=0.5U W=3U AS=7.35P AD=8.4P PS=10.9U PD=11.6U
* device instance $10 r0 *1 29.1,3.4 nmos4
M$10 6 5 1 1 nmos4 L=0.5U W=3U AS=7.65P AD=3.15P PS=11.1U PD=5.1U
* device instance $11 r0 *1 31.7,3.4 nmos4
M$11 1 15 6 1 nmos4 L=0.5U W=3U AS=3.15P AD=7.65P PS=5.1U PD=11.1U
* device instance $12 r0 *1 54.4,3.4 nmos4
M$12 8 5 1 1 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $13 r0 *1 80,3.4 nmos4
M$13 10 9 1 1 nmos4 L=0.5U W=3U AS=6.75P AD=6.75P PS=10.5U PD=10.5U
* device instance $14 r0 *1 47.45,3.4 nmos4
M$14 1 6 7 1 nmos4 L=0.5U W=3U AS=7.35P AD=8.4P PS=10.9U PD=11.6U
* device instance $15 r0 *1 38,4.9 nmos4
M$15 14 15 1 1 nmos4 L=0.5U W=6U AS=11.1P AD=8.1P PS=15.7U PD=8.7U
* device instance $16 r0 *1 41.2,4.9 nmos4
M$16 7 5 14 1 nmos4 L=0.5U W=6U AS=8.1P AD=13.8P PS=8.7U PD=16.6U
* device instance $17 r0 *1 69.8,21.1 pmos4
M$17 9 5 19 16 pmos4 L=0.5U W=6U AS=12.3P AD=8.1P PS=16.1U PD=8.7U
* device instance $18 r0 *1 73,21.1 pmos4
M$18 19 15 9 16 pmos4 L=0.5U W=6U AS=8.1P AD=14.7P PS=8.7U PD=16.9U
* device instance $19 r0 *1 54.4,21.1 pmos4
M$19 8 5 16 16 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
* device instance $20 r0 *1 3.5,19.6 pmos4
M$20 20 3 16 16 pmos4 L=0.5U W=9U AS=22.95P AD=9.45P PS=23.1U PD=11.1U
* device instance $21 r0 *1 6.1,19.6 pmos4
M$21 4 2 20 16 pmos4 L=0.5U W=9U AS=9.45P AD=22.95P PS=11.1U PD=23.1U
* device instance $22 r0 *1 12.4,19.6 pmos4
M$22 17 2 16 16 pmos4 L=0.5U W=9U AS=16.65P AD=12.15P PS=21.7U PD=11.7U
* device instance $23 r0 *1 15.6,19.6 pmos4
M$23 16 3 17 16 pmos4 L=0.5U W=9U AS=12.15P AD=20.7P PS=11.7U PD=22.6U
* device instance $24 r0 *1 80,21.1 pmos4
M$24 10 9 16 16 pmos4 L=0.5U W=6U AS=13.5P AD=13.5P PS=16.5U PD=16.5U
* device instance $25 r0 *1 38,19.6 pmos4
M$25 18 15 16 16 pmos4 L=0.5U W=9U AS=16.65P AD=12.15P PS=21.7U PD=11.7U
* device instance $26 r0 *1 41.2,19.6 pmos4
M$26 16 5 18 16 pmos4 L=0.5U W=9U AS=12.15P AD=20.7P PS=11.7U PD=22.6U
* device instance $27 r0 *1 21.85,19.6 pmos4
M$27 5 4 17 16 pmos4 L=0.5U W=9U AS=22.05P AD=25.2P PS=22.9U PD=23.6U
* device instance $28 r0 *1 29.1,19.6 pmos4
M$28 21 5 16 16 pmos4 L=0.5U W=9U AS=22.95P AD=9.45P PS=23.1U PD=11.1U
* device instance $29 r0 *1 31.7,19.6 pmos4
M$29 6 15 21 16 pmos4 L=0.5U W=9U AS=9.45P AD=22.95P PS=11.1U PD=23.1U
* device instance $30 r0 *1 47.45,19.6 pmos4
M$30 7 6 18 16 pmos4 L=0.5U W=9U AS=22.05P AD=25.2P PS=22.9U PD=23.6U
* device instance $31 r0 *1 61,21.1 pmos4
M$31 19 8 16 16 pmos4 L=0.5U W=6U AS=14.7P AD=8.1P PS=16.9U PD=8.7U
* device instance $32 r0 *1 64.2,21.1 pmos4
M$32 16 3 19 16 pmos4 L=0.5U W=6U AS=8.1P AD=12.3P PS=8.7U PD=16.1U
.ENDS FAX1
