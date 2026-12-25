The program gets a whole module on standard input and prints all its words on one line, or the number of the line that is wrong:

```console
$ printf 'JZ r0 done\nagain:\nJZ r1 again\ndone:\nHALT\n' | ./labels
5002 5401 f000
$ printf 'NOP\n\nJZ r0 nowhere\nHALT\n' | ./labels
error 3
```

- The first line of the text is line 1, and blank lines count.
- For a repeated label it is the line of the second one. For a label with no instruction behind it, it is the line of the label.
- With more than 256 instructions it is the line of the first one that is too much.
- No text in the tests has more than one mistake.
- It returns 0 in both cases. Reasons can go to standard error.
