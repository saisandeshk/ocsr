The tests give your program one line on its standard input. It prints the result:

```console
$ echo 'let x=3 in ifz(x-3,7,9/0)' | ./evaluate
7
$ echo '9/0' | ./evaluate
evaluate 1
```

- Take the three phases before along. When a phase fails, the program prints only that phase and the offset.
- The program returns 0 in all cases.
- In the tests a sum has up to 400 terms.
