The listener and the sender are one program:

```
$ ./talk listen /tmp/mine/talk
listening
1 opened
1 red
1 blue
1 closed
```

```
$ ./talk send /tmp/mine/talk red blue
```

- They speak over a `SOCK_SEQPACKET` socket, one message in each packet and nothing else in it. The tests also connect to your listener themselves, and listen for your sender.
- A message has 1 to 1000 bytes of text. When another word is given to `send`, it ends with status 1 and sends nothing.
- `send` ends with status 1 when nobody listens at the path, or when the listener goes away before everything is sent.
- `listen` prints `listening` once senders can connect. It gives each connection a number: 1, 2, 3 and so on, never the same twice. Each line is out as soon as it is printed.
- For a packet that is longer than 1000 bytes the listener prints `1 too long` in place of the message, and goes on with the next one.
- It serves at least 50 connections at a time, and none of them has to wait because another is silent.
- When there is something at the path already, or when the path is longer than the 107 bytes that fit, `listen` ends with status 1 and leaves everything as it is.
- After a `SIGTERM` the listener removes its path and ends with status 0. What it prints then is up to you.
