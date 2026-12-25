The tests use these two classes and the function. What the classes keep in private is up to you, and they may have more members.

```cpp
class descriptor {
public:
    explicit descriptor(int fd = -1);  /* takes over an open one; -1: none */
    int get() const;                   /* -1 when it has none */
};

class buffer {
public:
    buffer();                          /* has nothing */
    explicit buffer(std::size_t size); /* has so many bytes of its own */
    std::byte *data();                 /* nullptr when it has nothing */
    std::size_t size() const;
};

/* Reads this many bytes, fewer only when the input ends before that. The
   size of the buffer is what came. Throws a std::system_error when reading
   fails. */
buffer read_bytes(const descriptor &from, std::size_t size);
```

- Both classes can be moved, which never throws, and cannot be copied.
- After a move the old object has nothing: `size()` is 0, `data()` is `nullptr`, `get()` is -1. It can be destroyed, and something new can be moved into it.
- What an object had before something is moved into it is released at once.
- An object that is moved into itself stays as it is.

They also run your program with a path and a size. It reads the file into one buffer, moves that into a second, and prints how many bytes this has and whether they lie where the first had them:

```console
$ ./move three-bytes 3
3 bytes
same allocation: yes
```
