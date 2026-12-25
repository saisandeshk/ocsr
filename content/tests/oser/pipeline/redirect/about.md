The program works as before, now with all seven operations, and with programs that fault:

```console
$ echo '5002 4009 f000' | ./redirect
1 0 - -
2 1 0 -
3 2 - 0 jump 2
4 3 2 -
5 - - 2
halt after 2
r0=0000 r1=0000 r2=0000 r3=0000
$ echo '1007 6000 f000' | ./redirect
1 0 - -
2 1 0 -
3 2 1 0 r0=0007
4 - - 1
fault after 1
r0=0007 r1=0000 r2=0000 r3=0000
```

- A branch that is taken shows its target when it is in R. One that is not taken shows nothing.
- A word that is no instruction, and a fetch outside the program, go through the stages like an instruction. The last cycle is the one in which this fault is in R. It is not counted as retired.
- It returns 0 in all cases.
- Every program that is tested comes to an end.
