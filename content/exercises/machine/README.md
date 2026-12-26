# The lowest floor and the highest

**Environment** — Linux · C17 on x86-64

Two programs in C, one for each end of a computer. The first is a processor: it takes the bytes that a compiler has made and carries them out, one instruction after the other. The second is a web server: a browser asks it for a page, and it finds the file and sends it. Between the two lies everything else, such as memory, processes and files, and both of them stand on it.

Each works by itself and is finished when its tests pass.

**Before you start** — For the processor you should be able to read `48 01 f7` with a table beside you, and to say what a conditional jump asks. For the web server you should have used `fork`, and have opened a connection between two programs of your own.

1. [Run what the compiler made](processor.md)
1. [Send a page to a browser](web.md)

**Read and investigate** — Your processor can run a function, and your server can run a child for every visitor. How much would be missing until your processor could run your server?
