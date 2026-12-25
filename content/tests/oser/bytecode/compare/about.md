For each expression on its standard input the program evaluates the tree, compiles and verifies it, runs the instructions, and prints both results and the depths:

```console
$ echo 'let x=3 in ifz(x-3,x*x,1/0)' | ./compare
tree 9
vm 9
predicted 2 1
used 2 1
$ echo 'ifz(1,99,9/0)' | ./compare
tree evaluate 10
vm evaluate 10
predicted 2 0
used 2 0
```

- `predicted` is what your verifier says: the most values and the most bindings after any instruction. `used` is the same, but only for the instructions that ran without an error.
- When the scanner, the parser or the resolver fails, the program prints only that phase and the offset for this line.
- It returns 0 in all cases.
- Your generator of random expressions is not tested.
