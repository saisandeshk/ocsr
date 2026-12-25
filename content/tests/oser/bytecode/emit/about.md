The tests give your program one expression on its standard input. It prints the instructions, each with its index:

```console
$ echo 'let x=5 in x-2' | ./emit
0 PUSH 5
1 BIND
2 GET 0
3 PUSH 2
4 SUB
5 UNBIND
6 RET
```

- Take the scanner, the parser and the resolver of your [interpreter](../interpreter/README.md) along. When one of them fails, the program prints only that phase and the offset, for example `resolve 0`.
- It compiles and runs nothing: a division by zero is an ordinary program.
- It returns 0 in all cases.
- `ifz` is the next step. The offsets of the instructions are tested in the last one.
