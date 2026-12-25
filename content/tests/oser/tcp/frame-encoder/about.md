The tests call this function:

```c
enum { FRAME_HEADER = 4, FRAME_LIMIT = 65536 };

/* Writes the frame of a payload to `to`, which has room for the header and
   the payload. Returns the size of the frame, or 0 when the payload is
   longer than FRAME_LIMIT. Then nothing is written. */
size_t frame_encode(const void *payload, size_t length, unsigned char *to);
```

- An empty payload has a frame too, of four bytes.
- Nothing is written behind the frame. `to` can be any address, also an odd one.

They also run your program. It reads its whole standard input as one payload and writes the frame to standard output, and nothing else. When the input is longer than the limit, it writes nothing, says so on standard error and ends with status 1.
