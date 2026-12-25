Both programs are in your one file, and the first argument says which it is:

```console
$ ./topic-routing serve /tmp/me/socket /traffic
```

```console
$ ./topic-routing status /traffic
published 1, delivered 2, dropped 0
```

`serve` is the broker. It takes the path of its socket and the name of the shared memory object with its counters. The tests play the clients, over sockets of the type `SOCK_SEQPACKET`. A message has at most 1024 bytes, and a topic is a word of at most 64.

- `subscribe build` is answered with `subscribed build`. From then on this client gets the messages of the topic, each of them once, also when it asks again. It can follow several topics.
- `publish build all is done` sends `build all is done` to everyone who follows `build`, in the order of the publications. There is no answer.
- Any other message is ignored, and so is one that is too long.
- For each subscriber at most 64 messages wait in the broker. While there are so many, further ones are dropped for this subscriber alone.
- Whoever does not read holds up nobody, and what waited for a client that is gone is forgotten. Its topics are too.
- After `SIGTERM` the broker removes the path and the counters and ends with status 0. What still waits is not sent.
- As before, it does not touch what is already at the path, but ends with status 1. Then it does not touch the counters either. Old counters of a broker that crashed begin again at zero.
- While there is nothing to do, it sleeps.

`status` reads the counters from shared memory, not over the socket. `published` counts the publications. `delivered` counts the messages that a subscriber's socket has taken, and `dropped` those that were dropped. The answers to `subscribe` do not count. Without a broker it says so on standard error and ends with status 1.

No test can tell for sure whether `status` ever mixes the counters of two moments. That is for you to think through.
