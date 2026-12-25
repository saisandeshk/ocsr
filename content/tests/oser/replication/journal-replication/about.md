Both programs are in your one file, and the first argument says which it is. Then come the port on 127.0.0.1 and the file with the journal:

```console
$ ./journal-replication primary 9000 first
```

```console
$ ./journal-replication follower 9000 second
```

A journal has one record in each line, and the number of the line is the number of the record, from 1 on. When the last line has no line break, its record was cut off and counts as not there. No file is an empty journal, and a record has at most 1000 bytes.

The follower connects to the primary. The tests also take the place of either program, so the messages look like this in both directions:

| Bytes | |
| --- | --- |
| 4 | how many bytes follow, the first byte is the highest |
| 8 | the number of a record, the first byte is the highest |
| the rest | the text of the record without a line break; nothing in a message of the follower |

The follower
- says the number of the last record in its journal as soon as it is connected, and again whenever it has stored something. One message may stand for several records.
- confirms a record that it has already in the same way, with the number of its last one, and stores nothing.
- stores nothing that comes after a gap. It closes the connection and connects again.
- tries again after a tenth of a second when the primary is not there or the connection ends. It runs until it is stopped.

The primary
- takes each line of its input as the next record. It stores it in its own journal before it sends it.
- sends nothing before the follower has said what it has. Then it sends everything after that, and new records as they come. Whether it waits for one confirmation before it sends the next record is up to you.
- prints the number on a line of its own when the follower has confirmed more than ever before.
- goes on storing what comes in while the follower is away, or connected and not reading.
- takes a new connection in place of the one it has. It closes a connection on which the follower says it has more than the primary, and complains on standard error.
- runs until it is stopped, also after its input has ended.

Stored means that the record is in the file, and that `fsync` or `fdatasync` has returned. The tests look at both the moment a number arrives. They end either program with `SIGKILL` at any time and start it again at once with the same arguments.
