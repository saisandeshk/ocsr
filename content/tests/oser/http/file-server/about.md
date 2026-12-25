The tests start the server with a port and a time in milliseconds, in a folder that holds `site`:

```
$ ./tinyhttp 8080 5000
```

```
$ curl http://127.0.0.1:8080/
<h1>hello</h1>
```

It listens on 127.0.0.1. The routes are those of [the step about responses](N03b.md):

| Route | File | `Content-Type` |
| --- | --- | --- |
| `/` | `site/index.html` | `text/html` |
| `/style.css` | `site/style.css` | `text/css` |
| `/logo.png` | `site/logo.png` | `image/png` |

**Requests**

- `GET` and `HEAD` get `200 OK` with the file, or `404 Not Found` for another route and for a file that is not there. Every answer has a `Content-Length`. The body of an error is up to you.
- The connection stays open. Requests that arrive together are answered one after another, in their order.
- After `Connection: close` in a request, its answer is the last one, and then the server closes.
- A bad request, by the rules of [the step about the parser](N03a.md), gets `400 Bad Request`, and then the server closes. Examples are one without `Host`, and 8192 bytes without an end.
- A client that has shut down only its sending side still gets all its answers. Then the server closes.

**Files**

- Workers open the files. The tests make this slow for some of them. Meanwhile everyone else is served: at least one other file can be opened, and a route that is not in the table gets its `404` at once.
- At most 64 requests wait for their file at a time. Another one gets `503 Service Unavailable` at once, and its connection stays open.
- When a client goes away, the result of its request goes nowhere, whoever has its socket number by then.
- The memory in use does not depend on the size of the files, nor on how slowly they are read.

**Time**

- The server closes a connection when the given time has passed since it was opened, or since the last byte of the last answer was sent, and no complete request has come. Bytes that trickle in do not make this time longer.
- It also closes the connection of a client that takes nothing of an answer for that time. A slow client that goes on reading is served to the end.
- The time for which a file is slow does not count.
- A server with nothing to do uses no processor.

The server runs until it is stopped from outside, and serves at least 100 clients at a time. The version for macOS is not tested, and neither is your record about the TLS terminator.
