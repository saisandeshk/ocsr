Both programs are in your one file, and the first argument says which it is:

```console
$ ./echo server 9000
127.0.0.1:50211 3
127.0.0.1:50211 4
127.0.0.1:50211 0
```

```console
$ ./echo client 127.0.0.1 9000 red blue ''
red
blue

```

- The server waits on 127.0.0.1. For every datagram it prints the address and port of the sender and the number of bytes, at once, and returns the datagram to its sender. It runs until it is stopped.
- An empty datagram is one like any other.
- The limit is 1024 bytes. For a longer datagram the server prints `too long` in place of the number and returns nothing.
- The client sends one datagram for each word, waits for its reply and prints it with a line break, then goes on with the next word.
- Only a datagram from the address and port of the server is a reply. When none comes within half a second, the client says so on standard error and ends with status 1.
