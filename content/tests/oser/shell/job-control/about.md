The tests start your program on a terminal of its own, type commands and keys, and look at what the processes do.

- The prompt is `$ `, a dollar sign and a blank. It is printed when the program is ready for the next line, and nothing else it prints contains it.
- A line is a program with its arguments, separated by blanks, or one of `bg`, `fg` and `exit`. An empty line gives another prompt.
- There is one job at a time. The tests start no second one while the first is stopped or in the background.
- A job runs in a process group of its own. While it is in front, that group has the terminal. Whenever there is a prompt, your program has it.
- Ctrl-C ends the job in front and Ctrl-Z stops it. At the prompt they do nothing to your program or to a job in the background.
- `bg` lets a stopped job go on and gives the prompt back at once. `fg` puts the job in front again, going on if it was stopped, and the prompt comes back when it ends or stops.
- `bg` and `fg` without a job say so, and the prompt comes back.
- A program starts with the usual reaction to every signal, whatever yours ignores.
- A job that ended in the background is collected before the next prompt.

What the messages about jobs say is up to you. Saving and restoring the modes of the terminal is not tested.
