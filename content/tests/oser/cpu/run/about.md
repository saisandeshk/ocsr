The tests run your program as `./run <limit>`. The words of the machine program come on standard input in hexadecimal, with spaces or line breaks between them:

```console
$ echo '1003 1404 2100 4009 f000' | ./run 100
0 1003 r0=0003
1 1404 r1=0004
2 2100 r0=0007
3 4009 [9]=0007
4 f000
halt after 5
pc 4
r0=0007 r1=0004 r2=0000 r3=0000
[9]=0007
```

- First comes one line for each retired instruction: its PC, its word and its effect. A branch that is taken shows its target, `0 5002 jump 2`. One that is not taken, `NOP` and `HALT` show nothing.
- Then comes the reason, `halt`, `fault` or `limit`, with the number of retired instructions.
- The final state follows: the PC, the registers, and each data word that is not zero, in ascending order.
- Words and values have four hexadecimal digits, all other numbers are decimal.
- It returns 0 in all cases.

`step.c`, `decode.c` and `adder.c` in the same folder become part of the program by themselves.
