The tests run your program. It reads lines from its standard input and prints what each one means, without running anything. For `cat < in.txt | wc -w > count.txt` that is:

```
command cat
  input in.txt
command wc
  argument -w
  output count.txt
foreground
```

- Each command begins with its name. Below it come its arguments in order, then its input, then its output, each only if there is one.
- The last line says `foreground` or, when the line ended with `&`, `background`.
- For a line that is not valid the program prints `error` and nothing else, and goes on with the next line. What is wrong can go to standard error, in your own words.
- A line without any words prints nothing.

What the exercise leaves open:

- Words are separated by blanks or tabs. Operators need none around them: `ls|wc>n` has two commands.
- A redirection may stand anywhere in its command, also before the name. Two redirections of the same kind in one command are not tested.
- A command that has a redirection but no name is not valid.
- No line in the tests has more than 100 words, or more than 20 commands.

How you represent tokens is not tested: the kinds, the union and the views are between you and the compiler.
