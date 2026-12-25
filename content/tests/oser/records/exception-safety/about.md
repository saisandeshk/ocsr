This step uses your record reader and your sources. Copy them into this file. `outcome` and `byte_source` are the types of the [record parser](08d.md) and the [sources](08e.md). The tests use this class:

```cpp
class source_reader {
public:
    /* Both take over the source, and throw something derived from
       std::exception when they do not accept it. */
    explicit source_reader(std::unique_ptr<byte_source> source);
    void replace(std::unique_ptr<byte_source> source);

    /* Replaces the source with the file at this path. */
    void open(const char *path);

    /* The next record of the source that is in use now. */
    outcome next();
};
```

- A source is accepted when its first record can be read, or when it is empty. What comes behind the first record is found out by `next`.
- It is refused when its first record is broken, when `bytes()` throws, or when the pointer is null. A refused source is destroyed before the function has thrown its exception to the caller.
- When `replace` or `open` throws, the reader is what it was: the same source, and the same record comes next.
- When they return, the old source is destroyed, and the next record is the first of the new one.

The tests bring sources of their own, which count how many of them live and which fail when they are told to. What `main` does is up to you.
