The tests start the program in two ways.

Without arguments it reads one instruction from standard input and prints its word, or `error`, as the exercise says.

With the name of a file it translates all lines of the file:

```
$ cat good.asm
LDI r2 255

ADD r2 r1
HALT
$ ./encode good.asm
18ff 2900 f000
$ cat bad.asm
LDI r2 255

ADD r4 r1
$ ./encode bad.asm
bad.asm:3: not a register: "r4"
$ echo $?
1
```

- All words are in one line, with a space between them.
- If a line is wrong, nothing is printed on standard output. The message on standard error begins with the name of the file as it was given, a colon, the number of the first wrong line, and another colon. The rest of it is up to you.
- The tokens have any ASCII white space before, between and behind them. The last line can end without a newline.
- Mnemonics and registers are written exactly as in the exercise. Files here have at least one instruction and no labels.
