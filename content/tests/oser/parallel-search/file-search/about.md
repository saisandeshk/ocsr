The tests use this class and the function. What the class keeps in private is up to you.

```cpp
class line_file {
public:
    /* Opens the file. Throws a std::runtime_error, or something derived
       from it, when that is not possible. */
    explicit line_file(const std::string &path);

    /* Stores the next line without its line break. False when there is
       none left. Throws in the same way when reading fails. */
    bool next(std::string &line);
};

/* Whether the text occurs in the line. An empty text occurs in every line. */
bool contains(std::string_view line, std::string_view text);
```

- The last line counts also when no line break follows. An empty line is a line.
- The file is closed when the object goes, also when not all lines were read.

They also run your program. It prints the number of each line that contains the text, counted from 1, and ends with status 0, also when it finds nothing. When the file cannot be opened or read, a folder for example, it says so on standard error and ends with status 1:

```console
$ printf 'oak\nelm\noak tree\n' > trees
$ ./findone oak trees
1
3
```
