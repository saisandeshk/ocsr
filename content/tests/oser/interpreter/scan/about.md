The tests give your program one line on its standard input. It prints the tokens, each with its kind and its range:

```console
$ echo 'let x=12 in x' | ./scan
let [0,3)
name [4,5)
= [5,6)
number [6,8)
in [9,11)
name [12,13)
end [13,13)
```

- When something in the line is no token, the program prints only the word `scan` and the offset: `scan 2` for `3+@`.
- It returns 0 in both cases.
- The end of the line is no part of it. Whitespace is what `isspace` says in C.
- No line of the tests is longer than 1,000 bytes.
