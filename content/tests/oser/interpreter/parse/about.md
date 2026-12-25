The tests give your program one line on its standard input, and it prints the tree in prefix form:

```console
$ echo '8-3-1*2' | ./parse
(- (- 8 3) (* 1 2))
$ echo 'let x=1 in ifz(x,2,y)' | ./parse
(let x 1 (ifz x 2 y))
```

- Take your scanner along. When a line is no expression, the program prints only the phase that says so and the offset, for example `scan 2` or `parse 2`.
- A parser stops at the first token with which no expression can go on. The offset is where this token starts.
- The program returns 0 in all cases.
- In the tests up to 200 parentheses are nested.
