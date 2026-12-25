The program prints the same lines as in the [step before](stall.md). A jump that is taken shows where it goes, and the last part begins with `fault` when the program does not end with a `HALT`:

```
$ echo '5002 4009 f000' | ./redirect
1 F0 E- R-
2 F1 E0 R-
3 F2 E- R0 jump 2
4 F- E2 R-
5 F- E- R2
halt: 2 instructions, 5 cycles
r0=0000 r1=0000 r2=0000 r3=0000
$ echo '1003' | ./redirect
1 F0 E- R-
2 F1 E0 R-
3 F- E1 R0 r0=0003
4 F- E- R1
fault: 1 instructions, 4 cycles
r0=0003 r1=0000 r2=0000 r3=0000
```

- F shows every fetch, also one that is discarded in the same cycle, and one from a place behind the program.
- A jump that is not taken shows nothing in R.
- A word that is no instruction of the [machine](../cpu/README.md#machine-contract), and a place behind the program, move through the stages like an instruction. From the cycle on in which such a fault is in E, nothing is fetched. In R it ends the program. It does not count as an instruction, but its cycles count.

Now all seven operations come up. Every program here ends by itself.

You need your code of the step before.
