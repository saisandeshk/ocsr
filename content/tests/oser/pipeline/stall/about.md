The program works as before, now with `LD` as well:

```console
$ echo '1007 4003 3403 2500 f000' | ./stall
1 0 - -
2 1 0 -
3 2 1 0 r0=0007
4 3 2 1 [3]=0007
5 4 3 2 r1=0007
6 4 3 -
7 5 4 3 r1=000e
8 - - 4
halt after 5
r0=0007 r1=000e r2=0000 r3=0000
[3]=0007
```

- A load shows its register and the value, like the other instructions that write one.
- A stage that is held shows the same PC again.
- `JZ` is not used yet.
