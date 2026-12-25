Both programs are in your one file, and the first argument says which it is:

```console
$ ./half-close receiver 9000
$ ./half-close sender localhost 9000 photo.jpg
received 700
```

- The sender takes a name or an address. When the name has several addresses, it tries them until one answers. In the tests `several.test` is such a name: only its last address answers.
- It sends the bytes of the file and nothing else, and closes its sending side. Then it prints what the receiver says until the receiver closes the connection, and ends with status 0.
- When the file cannot be read, nobody answers, or the connection ends without a word from the receiver, the sender prints nothing on standard output, says so on standard error and ends with status 1. It looks at the file before it connects.
- The receiver listens on 127.0.0.1. It counts what a client sends until the client closes its sending side, and only then answers `received`, the number of bytes and a line break, and closes the connection. Then it takes the next client. It runs until it is stopped.
- What the receiver does with the bytes is up to you. A client that breaks off does not end it.

In some tests a socket takes and gives only two or three bytes in each call.

The capture and what it says about segments is for you: the tests do not look at it.
