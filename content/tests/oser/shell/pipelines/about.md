The tests run your shell and give it lines on its standard input. The lines are written as in the exercise on parsing, and `cd`, `pwd`, `set`, `get` and `exit` do what they did in the one on built-ins. Bring what you wrote there: copy it into this file, or keep it in files beside it.

- Standard output holds only what the programs and `pwd` and `get` print. The prompt goes to standard error, or appears only when the input is a terminal.
- The next line runs when all programs of this one have ended. A pipeline can have up to 20 commands.
- A built-in stands alone on its line, but its output may go to a file: `pwd > here.txt`.
- When something goes wrong, the shell says so on standard error and goes on with the next line. A line that is not valid starts nothing. A command whose file cannot be opened does not run. A program that does not exist is, for the rest of its pipeline, one that reads and writes nothing.
- A program finds the descriptors 0, 1 and 2 open and no others. After a line the shell itself has no more descriptors or children than before.
- `msh -t` traces: for every program that is started, a line on standard error has its PID and its name. Show the pipe ends as you like.
- `exit`, or the end of the input, ends the shell with status 0.

Not in the tests: `&` and the rest of job control, programs that read the lines meant for your shell, and a command that has both a file and a pipe for the same end. What you find in the trace of `strace` is for you.
