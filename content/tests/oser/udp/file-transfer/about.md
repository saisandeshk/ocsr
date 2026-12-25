Both programs are in your one file, and the first argument says which it is. The receiver is started first:

```console
$ ./transfer urecv 9001 copy.bin
```

```console
$ ./transfer usend 127.0.0.1 9001 original.bin
```

The tests put a relay of their own between the two, and also take the place of either. So the datagrams look like this, with the highest byte of each number first:

| Bytes | |
| --- | --- |
| 1 | `D` for a chunk, `A` for an acknowledgement |
| 4 | the identifier of the transfer, another one for each run of `usend` |
| 4 | the number of the chunk, from 1 on |
| 2 | how many bytes of the file follow, at most 1024; 0 in an acknowledgement |
| the rest | these bytes |

Each acknowledgement is about one chunk. Every chunk but the last holds 1024 bytes. The last holds fewer, so an empty chunk follows when the file ends with a full one, and an empty file is one empty chunk.

`usend`
- has at most 8 chunks under way: no number is 8 or more above the lowest that is not acknowledged,
- waits for each chunk 100 milliseconds, then 200, 400 and 800, and sends only this chunk again. When the fourth attempt is in vain too, it gives up with a message on standard error and status 1,
- listens only to acknowledgements of this transfer from the receiver's address and port,
- ends with status 0 when everything is acknowledged.

`urecv`
- waits on 127.0.0.1 for one transfer. The first chunk that it can accept says which one it is, and who sends it. Everything from others is ignored,
- accepts chunks up to 7 above the lowest that is missing, and acknowledges them at once, also those it had already. What is further ahead or malformed is neither kept nor acknowledged,
- acknowledges the chunk that completes the file when the whole file is written,
- ends when nothing of the transfer has come for one second: with status 0 when the file is complete, and with status 1 when it is not.

A file that cannot be opened is a message on standard error and status 1.
