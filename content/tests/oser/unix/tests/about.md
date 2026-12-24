Your answer is the script `tests.sh`. Here it is tested itself: it is started with `bash` in a folder that holds one `say.c`, a good one or one with a defect, and has to tell which.

- It builds the `say.c` of the folder it is started in, and checks it with no arguments, with one word and with two words.
- It prints one line for each check, its name and how it went: `none ok`, `one ok`, `two failed`. Other lines may stand before, between and after them.
- It ends with status 0 when all three pass, and with any other status when one fails or `say.c` does not build.
- A `say` that is left over from an earlier build may lie in the folder. It is not the one to check.
- The files with the expected output lie beside your script, so it looks for them there and not in the folder it is started in.

A check passes when the output is right to the last byte, nothing appears on standard error, and `say` ends with status 0.

Git, the debugger and the warnings of the compiler are for you: the tests do not look at them.
