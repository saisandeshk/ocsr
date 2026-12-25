The tests call these functions. What is inside a `struct frames` is up to you: they only hold a pointer to one.

```c
struct frames;

/* Frames 0 to count - 1, all free. NULL when there is no memory. */
struct frames *frames_new(size_t count);

/* Sets a free frame aside for good.
   False when it is not free, or there is no such frame. */
bool frames_reserve(struct frames *f, long frame);

/* Claims a free frame and returns its number, or -1 when none is free. */
long frames_claim(struct frames *f);

/* Returns a claimed frame.
   False when it is free, reserved, or there is no such frame. */
bool frames_return(struct frames *f, long frame);

/* The length of the longest run of free frames, 0 when none is free. */
size_t frames_longest_run(const struct frames *f);

void frames_free(struct frames *f);
```

- Which free frame a claim gets is up to you.
- There can be any number of frames from 1, not only multiples of 8 or 64.
- A million frames may take half a megabyte, everything included. That is room for a few bits per frame and not for a byte.

How you find out that a frame is reserved and not claimed is your decision: one bit cannot tell three states apart.
