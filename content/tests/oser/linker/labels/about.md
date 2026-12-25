The tests start the program with the name of a file, as in the [step before](encode.md):

```
$ cat example.asm
JZ r0 done
again:
JZ r1 again
done:
HALT
$ ./labels example.asm
5002 5401 f000
```

- A label is alone in its line. It can have any length.
- Errors look as before: nothing on standard output, a message on standard error that begins with the file, the line and two colons, and status 1.
- For a label that is there twice the line is that of the second one. For a name without a label it is the line of the jump. For a label with no instruction behind it, it is the line of the label.
- A file without any instruction, or with more than 256, is an error too. For these two the message does not need a line.
- No file in the tests has two errors of different kinds.

You need your code of the step before. The way without arguments is not needed any more.
