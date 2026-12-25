The program prints the same lines as in the [step before](bypass.md). A load shows the register that it writes:

```
$ echo '1007 4003 3403 2500 f000' | ./stall
1 F0 E- R-
2 F1 E0 R-
3 F2 E1 R0 r0=0007
4 F3 E2 R1 [3]=0007
5 F4 E3 R2 r1=0007
6 F4 E3 R-
7 F- E4 R3 r1=000e
8 F- E- R4
halt: 5 instructions, 8 cycles
r0=0007 r1=000e r2=0000 r3=0000
[3]=0007
```

While an instruction waits, it stays in E and the fetch behind it stays in F, so both show their PC again.

All programs here consist of `NOP`, `LDI`, `ADD`, `LD`, `ST` and `HALT` and have a `HALT`.

You need your code of the step before.
