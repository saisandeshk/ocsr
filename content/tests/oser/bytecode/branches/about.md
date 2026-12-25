As [in the step before](emit.md), the program prints the instructions of one expression. Now `ifz` belongs to it, with its parts in the order that the exercise gives:

```console
$ echo 'ifz(0,7,8)' | ./branches
0 PUSH 0
1 JZ 4
2 PUSH 8
3 JMP 5
4 PUSH 7
5 RET
```

The one `RET` comes after everything, and a jump to the end of an `ifz` goes to the instruction that follows it, also when that is another jump.
