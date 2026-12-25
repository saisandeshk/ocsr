The tests start your server as `multiplexing <port>` and play its clients. It listens on 127.0.0.1 and returns every frame to the client that sent it. The frames are those of the exercises before: a length of four bytes, then at most 65,536 bytes. Bring your decoder, in this file or beside it.

- A frame goes back when it is complete, and not a byte of it before. Each client gets its frames in the order it sent them.
- When a client closes its sending side, it still gets the replies to all its complete frames. Then the server closes the connection. Half a frame at the end is dropped.
- A length over the limit ends the connection of this client.
- While a client does not read its replies, the server stops reading from it. It keeps at most 1 MB for each client and answers the others as before. When the client reads again, nothing is missing.
- Whatever a client does, the others and the server go on. There can be 200 clients at the same time.
- Without anything to do the server does not use the processor.

If you give up on clients that take nothing, do so after five seconds at the earliest.

In some tests a socket takes and gives only two or three bytes in each call, or says `EAGAIN` now and then. Your test client, the traces and the regression are for you: the tests do not look at them.
