The broker and the status program are one program. `PATH` is the path of its socket, `NAME` the name of the shared memory object with the totals:

```
$ ./broker serve /tmp/mine/broker /broker-totals
serving
```

```
$ ./broker status /broker-totals
published 1
delivered 2
pending 0
dropped 0
```

The clients are the tests. They connect over `SOCK_SEQPACKET`, as in [the step about sockets](07c.md), and send one request in each packet:

| request | what the broker does |
| --- | --- |
| `subscribe TOPIC` | answers `subscribed TOPIC`. From now on this client gets each message with this topic |
| `publish TOPIC TEXT` | sends `TOPIC TEXT` to every client that has subscribed to the topic. No answer |
| anything else | answers `error`. The connection goes on |

- A topic has 1 to 31 bytes and no space. A text is everything after the space behind the topic, 1 to 1000 bytes. Two topics are the same only when all their bytes are.
- A client can subscribe to many topics, at least 1000, and publish as well. Its own messages come to it too when it has subscribed to them. A second subscription to the same topic is answered, but it changes nothing: each message comes once.
- The messages of one publisher arrive in the order in which they were sent.
- The broker prints `serving` once clients can connect, and serves at least 50 of them at a time.
- When the socket of a client takes no more, up to 16 messages wait in the broker for this client. Further ones are dropped for it, until there is room again. No other client notices.
- When a client goes away, its subscriptions go too, and its waiting messages are dropped.
- `published` counts the good `publish` requests. Each of them makes one copy for each subscriber. A copy is `delivered` when the socket has taken it, `pending` while it waits in the broker, and `dropped` when it is thrown away.
- `status` prints numbers of one moment: `delivered`, `pending` and `dropped` together are always all the copies of the `published` messages. They may be a moment old.
- A broker with nothing to do uses no processor.
- After a `SIGTERM` the broker removes its path and its shared memory object and ends with status 0, also when a client does not read. What happens to waiting messages then is up to you.
- `serve` ends with status 1 and changes nothing when there is something at the path or with the name already. `status` ends with status 1 when there is no broker with this name.
