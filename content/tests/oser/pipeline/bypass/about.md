The program works as `./stages` did, now with `ADD` and `ST` as well:

```console
$ echo '1005 1407 4009 f000' | ./bypass
1 0 - -
2 1 0 -
3 2 1 0 r0=0005
4 3 2 1 r1=0007
5 4 3 2 [9]=0005
6 - - 3
halt after 4
r0=0005 r1=0007 r2=0000 r3=0000
[9]=0005
```

- A store shows its data word and the value in the cycle in which it is in R.
- After the registers comes each data word that is not zero, in ascending order.
- `LD` and `JZ` are not used yet.
