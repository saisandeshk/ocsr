The tests use this class. What it keeps in private is up to you.

```cpp
class file {
public:
    /* Opens a regular file for reading. Throws a std::system_error with the
       number of the error when that is not possible, and std::runtime_error
       when it is something else than a regular file, such as a folder. */
    explicit file(const char *path);

    int fd() const;           /* open as long as the object lives */
    std::uint64_t size() const;
};
```

- When the object goes, its descriptor is closed. When the constructor throws, nothing stays open.
- A file cannot be copied or moved, neither into a new object nor into one that exists.
- 0 is a descriptor like any other.

They also run your program with one or more paths. It prints the size of each file on a line of its own. For a path that does not work it says why on standard error, goes on with the next, and ends with status 1:

```console
$ ./fdinfo three-bytes none empty
3
fdinfo: none: No such file or directory
0
```
