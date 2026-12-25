The tests start your relay between a sender and a receiver of their own:

```console
$ ./relay 9000 9001 drop=2 hold=3,4 copy=5
```

It waits on port 9000 of 127.0.0.1 and passes every datagram on to port 9001 of the same address, unchanged. It runs until it is stopped, also while nobody waits at the other port. The datagrams are numbered as they arrive, from 1 on, and an instruction is about one of these numbers:

- `drop=2`: datagram 2 goes no further.
- `copy=5`: datagram 5 is sent twice.
- `hold=3,4`: datagram 3 waits until 4 has come, and follows it.
- `delay=6,100`: datagram 6 goes on 100 milliseconds after it came. All others pass meanwhile.

There are at most 200 instructions, at most one for each number. One that cannot be read ends the relay with status 1 and a message on standard error.

- What the receiver returns goes to the port that sent last. Replies are numbered by themselves, and `reply-` in front makes an instruction about them: `reply-drop=7`. The next exercises need this.
- At most 64 datagrams wait at a time in each direction. One more that would have to wait is lost.
- A datagram has at most 2048 bytes.
- While nothing is to do, the relay sleeps.

What the relay prints is up to you. The run with two network namespaces is not tested.
