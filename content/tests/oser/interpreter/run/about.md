The program works as in the Workshop tests of the exercise, for each line of its standard input:

```console
$ printf 'let x=4 in x*x\nx\n2/(3-3)\n6*7\n' | ./run
16
resolve 0
evaluate 1
42
```

- For an empty line it prints `parse 0`.
- It returns 0, also when lines failed.
- Lines of the tests have up to 1,000 bytes, with up to 200 nested parentheses and sums of up to 400 terms. What happens beyond a limit of yours is not tested.
