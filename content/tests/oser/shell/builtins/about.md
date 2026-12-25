The tests run your program and give it commands on its standard input, one on each line, with blanks between the words.

- Standard output holds only what `pwd` and `get` print, each with a line break. The prompt goes to standard error, or appears only when the input is a terminal.
- `pwd` prints the full path of the current directory. `cd` takes one path, relative or not.
- `get` finds what `set` has stored, and also what was in the environment when the program started. A value is a single word, and setting a name again replaces it.
- A command that fails says so on standard error and changes nothing, and the next one runs as usual. That is a directory that does not exist, a name that is not set, a command you do not know, or the wrong number of arguments.
- A line without words does nothing.
- `exit`, or the end of the input, ends the program with status 0. After `exit` nothing more runs.

`cd` without a path is up to you: the tests do not use it. How the table and the state are made is not tested either.
