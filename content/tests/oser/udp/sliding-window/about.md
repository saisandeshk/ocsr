The tests start your program with the width of the window and the number of messages. They write what happens to its standard input, one event on each line, and read what the sender does:

```console
$ printf 'ack 1\nack 3\ntimeout 2\n' | ./window 3 8
send 1
send 2
send 3
send 4
again 2
```

- `ack 3` confirms message 3, and only this one. `timeout 2` says that the time for message 2 is over.
- `send 4` is printed when message 4 is sent for the first time, `again 2` when message 2 is sent once more. After an event all messages that may be sent now are sent, the lowest number first.
- The messages are numbered from 1 on. After the last one there is nothing more to send.
- An acknowledgement or a timeout for a message that was not sent yet, or that is confirmed already, changes nothing.
- When all messages are confirmed the program prints `done` and ends. At the end of the input it ends too. The status is 0 in both cases.

The window has at most 1000 places, and there are at most a billion messages. Other input than this is not tested.
