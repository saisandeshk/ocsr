The tests call these two functions:

```c
/* Copy the file `from` to the new file `to`. True if every byte is there. */
bool copy_buffered(const char *from, const char *to); /* read and write */
bool copy_mapped(const char *from, const char *to);   /* from a mapping */
```

- `copy_mapped` gets the bytes of `from` through `mmap` and never through `read`. How it writes them is up to you.
- `to` is always a new file. When there is something with this name already, both return false and leave it as it is.
- They also return false when `from` cannot be read or the disk is full. Then no half copy stays behind.
- A `read` or a `write` may move fewer bytes than it was asked for. In some tests they always do.
- Nothing stays open or mapped after the return.

Comparing the outputs with the original, and the two ways with each other, is what your `main` is for. The tests do not run it. They cannot see either whether a copy would survive a crash.
