The tests start the program with the names of the files, the one with the entry point first:

```
$ cat launcher.asm
JZ r0 work
HALT
$ cat worker.asm
work:
LDI r2 7
ST r2 9
HALT
$ ./image launcher.asm worker.asm
module launcher.asm 0
module worker.asm 2
symbol work worker.asm+0 2
patch launcher.asm+0 work 5002
image 5002 f000 1807 4809 f000
visited 0 2 3 4
halt
[9]=0007
```

- `module` has the name of a file and its base.
- `symbol` has a label, the file and the offset there, and its address in the image. These lines have the order of the files and of the labels in them.
- `patch` has the place of a jump, the name, and the word after the patch, in the order of the image.
- `visited` has the PC of each instruction that was executed.
- Then comes how it ended: `halt`, `fault`, or `limit` after 1,000 instructions.
- At last come the data words that are not zero, by their address.
- There can be one file or many.
- If a file is wrong, or the modules do not fit together, the program prints nothing on standard output, a message on standard error, and ends with status 1. For a wrong line the message begins as in the steps before. If the machine program ends in a fault, that is no error of yours: the status is 0.

You need your code of [object](object.md) and [layout](layout.md), and `step` or something like it from the [16-bit CPU](../cpu/step.md).
