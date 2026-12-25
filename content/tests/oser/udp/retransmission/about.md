Both programs are in your one file, and the first argument says which it is:

```console
$ ./reliable receiver 9001
one
two
```

```console
$ ./reliable sender 127.0.0.1 9001 one two
```

The sender sends each word as a message, numbered from 1 on, one after the other. The tests also take the place of either program, so the datagrams look like this:

| Bytes | |
| --- | --- |
| 1 | `D` for a message, `A` for an acknowledgement |
| 4 | the session, the first byte is the highest |
| 4 | the number of the message, the first byte is the highest |
| the rest | the text of the message, at most 1000 bytes; nothing in an acknowledgement |

The sender
- chooses another session number for each run,
- sends a message at most four times. It waits 100 milliseconds for the acknowledgement, then 200, 400 and 800. After that it says on standard error that it gives up, and ends with status 1. Every message begins with 100 again,
- goes on only with the acknowledgement of this message in this session, from the receiver's address and port. Everything else changes nothing, not even the time it waits,
- ends with status 0 when the last message is acknowledged. That nobody waits at the port yet is no reason to end earlier.

The receiver
- waits on 127.0.0.1 and runs until it is stopped,
- prints the text of a message and a line break at once, before it acknowledges it,
- begins a new session with message 1 of a session it does not know,
- neither prints nor acknowledges what is not a message, and what is neither the next message of the session nor one that it had.
