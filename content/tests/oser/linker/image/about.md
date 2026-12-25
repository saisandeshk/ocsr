The tests run your program with the files of the modules, in their order:

```console
$ printf 'JZ r0 work\nHALT\n' > a.s
$ printf 'work:\nLDI r2 7\nST r2 9\nHALT\n' > b.s
$ ./image a.s b.s
symbol work 2 + 0 = 2
patch 0 5002 work
image 5002 f000 1807 4809 f000
visited 0 2 3 4
halt
[9]=0007
```

- Each definition is a line with the base of its module, its offset in there and its address. They come in the order of the modules, and in a module in the order of the text.
- Then each patch: the address of the word, the finished word and the name. They come in the order of their addresses.
- `visited` has the PCs of all instructions that were executed. Behind it comes `halt` or `fault`, and then each data word that is not zero, in ascending order.
- Words have four hexadecimal digits, all other numbers are decimal.
- It returns 0, also after a fault.

When a line cannot be translated, the program prints only `error b.s 4` with the file and the line. When the modules do not fit together, it prints only `error`. Then it returns 1.

`object.c` and `layout.c` become part of the program by themselves, and so do `step.c`, `decode.c` and `adder.c` of your [CPU](../cpu/README.md) when you copy them into this folder. Every program that is tested comes to an end.
