The tests start the program with the name of a file, and it prints the module that it made:

```
$ cat example.asm
start:
JZ r1 start
JZ r2 next
JZ r3 4
$ ./object example.asm
words 5400 5800 5c04
define start 0
patch 0 start
patch 1 next
```

- First come the words, then the definitions in the order of the file, and then the patches in the order of the words.
- A name without a label is no error any more. All other errors of the [step before](labels.md) stay errors and look the same.

You need your code of the step before. The next step takes its modules in memory, so keep them in a struct and print them only here.
