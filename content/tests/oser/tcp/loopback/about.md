Both programs are in your one file, and the first argument says which it is:

```console
$ ./loopback server 9000
$ ./loopback client 127.0.0.1 9000
hello
```

- The server can be reached at the address 127.0.0.1 only. It takes one connection, sends `hello` and a line break, closes the connection and ends with status 0.
- The server can be started again on the same port right after it ended.
- The client prints every byte it receives until the server closes the connection, and ends with status 0. It does not know how long the greeting is, or in how many pieces it comes.
- When the port is taken or nobody answers, the program prints nothing on standard output, says so on standard error and ends with status 1.

The tests play the other side themselves, so the client meets servers that are not yours, and the server clients.
