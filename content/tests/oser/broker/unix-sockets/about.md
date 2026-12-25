Both programs are in your one file, and the first argument says which it is. The second is the path at which they find each other.

```console
$ ./unix-sockets listen /tmp/me/socket
1: red
1: blue
1 closed
```

```console
$ ./unix-sockets send /tmp/me/socket red blue
```

The sockets are of the type `SOCK_SEQPACKET`. The tests also take the place of either program, and send every message in one piece without anything added.

`listen`
- numbers its senders from 1 on, in the order in which they connect. It prints a line for every message and one when a sender is gone, each as soon as it happens,
- serves many senders at the same time. One that says nothing holds up nobody,
- takes messages of up to 1024 bytes. Of a longer one nothing is printed but `1: too long`, and the next message is read as usual,
- does not touch what is already at the path. It says so on standard error and ends with status 1,
- ends with status 0 after `SIGTERM`, and removes its path before,
- sleeps while there is nothing to do.

`send` sends every argument as a message of its own, then closes and ends with status 0. When it cannot connect, or a message is longer than 1024 bytes, it says so on standard error and ends with status 1.

A path that does not fit into an address is an error for both. No message in the tests is empty or has a line break in it.
