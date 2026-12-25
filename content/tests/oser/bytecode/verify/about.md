The tests give your program instructions on its standard input, one per line. It prints whether it accepts them, and if so how many values and how many bindings there are at most:

```console
$ printf 'PUSH 5\nBIND\nGET 0\nPUSH 2\nSUB\nUNBIND\nRET\n' | ./verify
accepted 2 1
$ printf 'PUSH 0\nJZ 3\nPUSH 1\nPUSH 2\nRET\n' | ./verify
rejected
```

- The depths count after each instruction, on every path, whether it will be taken or not.
- A line that is not in the table of the exercise is rejected: another name, an operand that is missing or too much, or a number above 65535.
- So is a program without any instruction.
- It returns 0 in both cases.
- No program of the tests has more than 1,000 instructions.
