The tests call these functions. What is inside a `struct decoder` is up to you.

```c
enum { FRAME_LIMIT = 65536 };

/* One message, in one allocation. */
struct frame {
    size_t length;
    unsigned char bytes[];
};

struct decoder;

/* Every complete message goes to `deliver`, with the caller's context. From
   then on it belongs to the callback, which frees it with free. */
struct decoder *decoder_new(void (*deliver)(struct frame *f, void *context),
                            void *context);

/* The next n bytes of the stream. Returns false once a length was over the
   limit: then no more messages are delivered, whatever follows. */
bool decoder_feed(struct decoder *d, const void *bytes, size_t n);

/* Whether the stream may end here: not in the middle of a header or message,
   and not after a length that was over the limit. */
bool decoder_ended(const struct decoder *d);

void decoder_free(struct decoder *d);
```

- A message is delivered during the call that brings its last byte. An empty one is complete with its header.
- The bytes given to `decoder_feed` belong to the caller, who uses the memory again after the call.
- A length over the limit is refused before anything is allocated for it.
- `decoder_free` releases what the decoder still holds, also half a message. Messages that were delivered are not its business any more.

They also run your program. It reads frames from standard input and prints each payload with a line break after it. When the input ends in the middle of a frame or a length is over the limit, it prints the messages before that, says what is wrong on standard error and ends with status 1.

Fuzzing is for you, though one of the tests comes close.
