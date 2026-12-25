The bytes that wait for the reader are kept in a queue. The tests call it directly:

```c
enum { QUEUE_FULL = 65536, QUEUE_LOW = 32768 };

struct queue;

struct queue *queue_new(void);
void queue_free(struct queue *q);

/* How many bytes may come in now. At QUEUE_FULL bytes the queue pauses and
   says 0, until fewer than QUEUE_LOW are left. Otherwise it is what is
   missing to QUEUE_FULL. */
size_t queue_wants(const struct queue *q);

/* n more bytes, never more than queue_wants said. The queue keeps a copy. */
void queue_put(struct queue *q, const void *bytes, size_t n);

/* The oldest bytes and how many of them lie in one piece: at least one if
   the queue is not empty. */
const void *queue_next(const struct queue *q, size_t *n);

/* The n oldest bytes have been written. */
void queue_drop(struct queue *q, size_t n);
```

They also run your program as `relay <port> <reader's port> <milliseconds>`. It connects to the reader on 127.0.0.1, listens there for senders on its own port, and passes on what they send.

- The bytes of one sender reach the reader in their order. Those of several may be mixed in any way.
- What a sender sent before it closed its side still reaches the reader. Senders come and go, and the relay goes on. A sender that breaks off ends only its own connection.
- While the queue is paused nothing is read from any sender. The relay then waits without using the processor, and it uses less than 20 MB of memory however much is sent.
- A sender that sends nothing for so many milliseconds is disconnected.
- When the reader takes nothing for so many milliseconds although bytes wait for it, or closes its connection, the relay ends with status 1.

There is one thread, and never a wait outside `poll`.
