The tests give your program one line on its standard input. It prints the tree as in [the step before](parse.md), and after each name that is used an `@` with its distance:

```console
$ echo 'let x=2 in let y=x in x+y' | ./resolve
(let x 2 (let y x@0 (+ x@1 y@0)))
$ echo 'ifz(0,4,z)' | ./resolve
resolve 8
```

- Take your scanner and your parser along. When a phase fails, the program prints only that phase and the offset.
- With several names that have no binding, the first one in the line counts.
- The program returns 0 in all cases.
