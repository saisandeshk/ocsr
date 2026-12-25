The tests use this class and the function. What the class keeps in private is up to you.

```cpp
class mapping {
public:
    /* Maps a file for reading. Throws a std::runtime_error, or something
       derived from it like std::system_error, when that is not possible. */
    explicit mapping(const char *path);

    std::span<const std::byte> bytes() const; /* all of the file */
};

/* The bytes before the first '\n', or all when there is none: a view into
   the same text. */
std::string_view first_line(std::string_view text);
```

- An empty file is a mapping of no bytes, not an error. A folder is an error.
- When a mapping goes, or its constructor throws, neither a mapped page nor a descriptor stays behind.
- A mapping cannot be copied. Whether it can be moved is up to you.
- A zero byte is a byte like any other.

They also run your program with a path. It prints the first line of the file and a line break. For an empty file it prints `0 bytes`. When the file cannot be mapped it says so on standard error and ends with status 1:

```console
$ printf 'red\nblue' > colors
$ ./firstline colors
red
```

The comparison with ordinary input is for you.
