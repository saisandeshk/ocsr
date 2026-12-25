The tests run your program as `./stages`. The words of the machine program come on standard input in hexadecimal, as for the [CPU](../cpu/README.md):

```console
$ echo '1003 1404 f000' | ./stages
1 0 - -
2 1 0 -
3 2 1 0 r0=0003
4 3 2 1 r1=0004
5 - - 2
halt after 3
r0=0003 r1=0004 r2=0000 r3=0000
```

- Each cycle is one line: its number, the PC in F, in E and in R, and what the instruction in R writes. A `-` is an empty stage.
- F also shows a PC when its word is thrown away in the same cycle, like the 3 in the fourth line.
- The last cycle is the one with the `HALT` in R. Then come the number of retired instructions and the registers.
- Values have four hexadecimal digits, all other numbers are decimal.
- Only `NOP`, `LDI` and `HALT` are used. There is always a `HALT`, but more words can follow it.

`decode.c` of your CPU becomes part of the program by itself when you copy it into this folder. The next steps go on from this program.
