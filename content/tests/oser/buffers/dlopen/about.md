The tests are for the client that loads a library by its path, and for the library itself. Both are in your file.

The library exports this one function, which is your field splitter behind a narrow door:

```c
/* Writes the lengths of the first `room` fields. Returns how many fields
   there are, which can be more. */
size_t field_lengths(const char *line, size_t length,
                     size_t *lengths, size_t room);
```

The program is started as `./dlopen <library> <function> <line>`. It opens the library at this path, looks the function up by its name, calls it with the line and prints the lengths, with one blank between two numbers and a line break at the end:

```console
$ ./dlopen ./libfields.so field_lengths 'red,,blue,'
3 0 4 0
```

- The function has the type above, whatever its name is. The tests also bring libraries of their own.
- When the library cannot be opened or the function is not in it, the program says so on standard error, prints nothing else and ends with status 1.
- There is no limit to the number of fields.
- For the library the tests compile your file with `gcc -shared -fPIC`. Apart from `main`, it exports nothing but `field_lengths`: helpers stay hidden.

The static client, the client that is linked with the shared library, and the relocation entries are for you: the tests do not look at them.
