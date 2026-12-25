The program works as in the Workshop tests of the exercise: one line on standard input, and the number or `error` on standard output.

```console
$ echo '8 3 SUB 2 MUL RET' | ./stack
10
$ echo '4 SUB RET' | ./stack
error
```

- What comes after a `RET` does not run.
- 16 values on the stack are enough for every program that returns a number. A longer one must not break yours.
- It returns 0 in both cases.
- Your trace and the reasons for an error can go to standard error. The tests do not look at them.
