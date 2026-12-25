Both programs are in your one file, and the first argument says which it is:

```console
$ ./echo server 9000
$ printf redblue | ./echo client 127.0.0.1 9000
same
```

- The server listens on 127.0.0.1 and returns every byte as it comes, until the client has closed its sending side. Then it closes the connection and takes the next client. It runs until it is stopped.
- A client that breaks off in the middle ends its own connection, not the server.
- The client sends all of its standard input, at most 4000 bytes, and reads back exactly as many bytes. It prints `same` when they are the same, and otherwise `different`. Both end with status 0.
- The client does not wait for the server to close the connection: a server is free to keep it open.
- When nobody answers, or the connection ends too early, the client prints nothing on standard output, says so on standard error and ends with status 1.

In some tests a socket takes and gives only two or three bytes in each call, as a slow network may. How many bytes went through is what `read`, `write`, `recv` and `send` return.
