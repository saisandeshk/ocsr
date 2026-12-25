Both copies are in your one file, and the first argument says which it is. Then come the port for clients, the port on which the primary waits for the follower, and the file with the journal:

```console
$ ./primary-backup primary 9000 9001 first
```

```console
$ ./primary-backup follower 9002 9001 second
```

All ports are on 127.0.0.1. How the two talk to each other and what their files look like is up to you. You can make others beside them.

A client sends lines, and each one is answered with a line, in the same order:

| Request | Answer |
| --- | --- |
| `ana 7 put colour dark blue` | the position of the update in the journal, from 1 on |
| `ana 8 delete colour` | the same, also when there is no such key |
| `get colour` | `value dark blue`, or `none` |
| `status` | from the primary `stored 41 follower 40`, from the follower `stored 40` |

- An update begins with the client and the number of its request. A client and a key are single words, a value is the rest of the line. No line has more than 1000 bytes.
- The last update of a client may come again, also over another connection and after a restart. It gets the same answer as before and changes nothing.
- An update is answered with `refused` when its client has used the number for another one, or a higher number already. So is every line that is none of these requests.
- The primary answers an update once it has saved it with `fsync` or `fdatasync`. It does not wait for the follower.
- In `status`, `follower` is the position up to which the follower has confirmed that it stored everything, and 0 while the primary has not heard from it since it started.
- The follower answers `get` from its own copy, also while it is behind or the primary is away. It refuses every update.
- Several clients are connected at the same time, and one that says nothing holds nobody up.
- The follower tries again after a tenth of a second when the primary is not there or the connection ends.

The tests put a relay between the two, which holds messages back and breaks connections in the middle of one. They also end either program with `SIGKILL` at any moment and start it again with the same arguments. Catching up after the journal has been made shorter is not tested.
