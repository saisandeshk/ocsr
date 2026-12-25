The program prints the same lines as in the [step before](stages.md). New are the effect of a store, and at the end each data word that is not zero, by its address:

```
$ echo '1003 2000 2000 4009 f000' | ./bypass
1 F0 E- R-
2 F1 E0 R-
3 F2 E1 R0 r0=0003
4 F3 E2 R1 r0=0006
5 F4 E3 R2 r0=000c
6 F- E4 R3 [9]=000c
7 F- E- R4
halt: 5 instructions, 7 cycles
r0=000c r1=0000 r2=0000 r3=0000
[9]=000c
```

Addresses are decimal. All programs here consist of `NOP`, `LDI`, `ADD`, `ST` and `HALT` and have a `HALT`.

You need your code of the step before.
