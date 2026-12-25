The tests write the words of a program to standard input, in hexadecimal and with spaces between them, and compare what your program prints:

```
$ echo '1003 1404 f000' | ./stages
1 F0 E- R-
2 F1 E0 R-
3 F2 E1 R0 r0=0003
4 F- E2 R1 r1=0004
5 F- E- R2
halt: 3 instructions, 5 cycles
r0=0003 r1=0004 r2=0000 r3=0000
```

- Each cycle has a line with its number, from 1 on, and the PC of the instruction in each stage. `-` is an empty slot.
- When an instruction in R writes a register, the line ends with the new value.
- From the cycle on in which `HALT` is in E, nothing is fetched.
- Then come the number of retired instructions and of cycles, and the registers.
- PCs and counts are decimal. Words have four hexadecimal digits.

All programs here consist of `NOP`, `LDI` and `HALT` and have a `HALT`. The later steps print the same lines, so you can go on with this program.
