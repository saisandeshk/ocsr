The writer and the reader are one program. The ring stays in a shared memory object between its runs:

```
$ ./ring make /events 2
$ ./ring write /events 1 3
wrote 1
wrote 2
wrote 3           only after the reader has taken an event
```

```
$ ./ring read /events 3
1
2
3
$ ./ring remove /events
```

- `make NAME SLOTS` creates an empty ring with room for 1 to 1000 events. With another number, or when there is something with this name already, it ends with status 1 and changes nothing.
- `write NAME FIRST LAST` puts these numbers into the ring, one after another, and prints `wrote N` when the reader can have event `N`.
- `read NAME COUNT` takes so many events and prints their numbers. Both end with status 1 when there is no ring with this name.
- Each line is out as soon as it is printed.
- There is one writer and one reader at a time. Another writer can go on after the first one has ended, and so can another reader.
- A program that waits sleeps until the other one wakes it. It does not look again and again.
- A program that gets a `SIGUSR1` while it waits prints `waiting` and goes on waiting.
- A program that gets a `SIGTERM` while it waits ends with status 0. The ring is as if it had never waited. The tests send signals only to a program that waits already.
- `remove NAME` removes the name.
