The tests call these functions. What is inside a `struct ring` is up to you.

```c
struct ring;

/* How many bytes a ring with so many slots takes, slots included. */
size_t ring_size(size_t slots);

/* Makes an empty ring of memory that several processes share. */
void ring_init(struct ring *r, size_t slots);

/* Puts an event behind the others. While there is no room, it waits.
   Returns 0, or -1 when a signal interrupted the wait: then the event is
   not in the ring. */
int ring_put(struct ring *r, int event);

/* Takes the oldest event out. While there is none, it waits.
   Returns 0, or -1 when a signal interrupted the wait: then no event is
   taken. */
int ring_take(struct ring *r, int *event);
```

- One process puts and another one takes. The tests make both with `fork`.
- The memory is shared and aligned, but not empty. In some tests it lies at another address in each process.
- There is room for exactly as many events as there are slots, also when there is only one.
- Who waits sleeps, and does not keep the processor busy.

What `main` does is up to you: the program with a writer and a reader is yours to try. So is the thought about a producer that is interrupted between its reservation and its event.
