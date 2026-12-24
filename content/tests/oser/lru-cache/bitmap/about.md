The tests call these functions. What is inside a `struct store` is up to you: they only hold a pointer to one. A record is one whole number here.

```c
struct store;

/* Empty, with this many slots. NULL when there is no memory. */
struct store *store_new(size_t slots);

/* Puts a record into a free slot and returns its number, from 0.
   -1 when every slot is taken. */
long store_add(struct store *s, int record);

/* False when this slot holds no record, or there is no such slot. */
bool store_get(const struct store *s, long handle, int *record);
bool store_remove(struct store *s, long handle);

void store_free(struct store *s);
```

- Which free slot a new record gets is up to you.
- Any number can be given as a handle, also a negative one or one that is far too large.
- A store can have any number of slots from 1, not only multiples of 8 or 64.
- Finding a free slot has to look at whole words of the bitmap: filling 100,000 slots has to be done within two seconds.

The tests do not use a handle again after its record was removed and the slot was given away. So the optional generation number is not tested, and with it a handle would no longer be the slot number that the tests expect.

Following a slot with a watchpoint is for you.
