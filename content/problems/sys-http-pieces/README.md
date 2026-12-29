---
name: sys-http-pieces
title: A request that arrives in pieces (an HTTP parser)
tags: [networks, HTTP, parsing]
difficulty: Advanced
---

## Statement

A connection delivers bytes, and no messages. A request can arrive in one piece, in fifty, or together with the next one, and a piece can end in the middle of a word. A server that parses "what `read` has returned" works until the first slow client. You write a parser that does not care: it gets the pieces, keeps what is incomplete, and hands out requests when they are complete.

A request looks like this. Each line ends with the two bytes `\r\n`, an empty line ends the *head*, and then come as many bytes of *body* as `Content-Length` says, or none if there is no such header.

```text
POST /count HTTP/1.1\r\n
Host: example.com\r\n
Content-Length: 5\r\n
\r\n
hello
```

Write a function and a class.

- `parse_head(head)` gets the bytes of a head without the empty line and without the last `\r\n`. It returns `(method, target, headers)`, with a dictionary from header names in lowercase to values.
- `Parser(max_head=8192, max_body=1_000_000)` has two methods. `feed(data)` takes the next piece and returns nothing. `next()` returns the next complete `Request(method, target, headers, body)`, or `None` if more bytes are needed.

What is wrong is reported with `BadRequest(status)`, which is given, with the status that the server should answer.

### Example

Two requests, cut into pieces of 9 bytes. The second is complete only with the last piece.

```python
data = b"GET /a HTTP/1.1\r\nHost: x\r\n\r\n"
data += b"POST /b HTTP/1.1\r\nContent-Length: 5\r\n\r\nhello"
parser = Parser()
for i in range(0, len(data), 9):
    parser.feed(data[i : i + 9])
    while request := parser.next():
        print("after", i + 9, "bytes:", *request)

parser.feed(b"BREW /pot HTTP/9\r\n\r\n")
try:
    parser.next()
except BadRequest as error:
    print(error.status)
```

```text output
after 36 bytes: GET /a {'host': 'x'} b''
after 72 bytes: POST /b {'content-length': '5'} b'hello'
505
```

### Rules

- The first line has exactly three parts, none of them empty, with one space between them. Otherwise the status is 400. If the third one is not `HTTP/1.0` or `HTTP/1.1`, it is 505.
- A header line is a name, a colon and a value. The name has at least one character and no space or tab, also none before the colon. Spaces and tabs around the value are removed, and the value may be empty. Otherwise the status is 400. If a name comes twice, the values are joined with `", "`.
- A `\r` or a `\n` that is not part of a `\r\n` is a 400.
- The value of `Content-Length` consists of the digits 0 to 9 only, at least one, otherwise 400. If there is a `Transfer-Encoding`, the status is 501.
- A head may have `max_head` bytes, with the empty line and its `\r\n`. If it has more, the status is 431, and `next()` says so as soon as `max_head` bytes without an end are there. A `Content-Length` above `max_body` is a 413, also before the body has arrived.
- If several things are wrong in one head, the first of these counts: the first line, the header lines, `Transfer-Encoding`, `Content-Length`.
- After an error every further `next()` raises a `BadRequest` with the same status. Requests that were complete before are returned first.
- Head bytes are decoded with `latin-1`, so that each byte is one character. `body` is of type `bytes`.

### Hints

<details>
<summary>Hint 1: two states</summary>

The parser waits either for the end of a head, or for the rest of a body whose length it knows. What has to be kept between two calls in each of the two cases?

</details>

<details>
<summary>Hint 2: when is a head too long?</summary>

Look for `\r\n\r\n` in the first `max_head` bytes only. If it is not there, two cases remain: there are fewer bytes than that, or there are not.

</details>

<details>
<summary>Hint 3: a stray newline</summary>

Split the head at `\r\n`. If a `\r` or `\n` is left in any of the lines, it was not part of a pair.

</details>

## Explanation

The parser knows nothing about sockets. It gets bytes and gives requests, so it can be tested with every way to cut a text, and the same code works with threads, with an event loop and with a file. Many libraries are built like this today.

The most common mistake is to look at a piece instead of the buffer. If `\r\n\r\n` is cut in the middle, neither piece contains it. The second most common one is to throw away what comes behind the first request. A client may send the next request without waiting.

Why be so strict with two lengths? Between the client and your server there is often another server that forwards requests. If a request has two different lengths, or a length and a `Transfer-Encoding`, the two servers may disagree about where it ends. What one takes for a body, the other takes for the next request, and somebody can slip a request past a check like this. This is known as *request smuggling*. In doubt, a refusal is the safe answer. Here two `Content-Length` headers are joined to `"5, 6"`, and that has a character that is no digit.

`int()` would be too friendly here. It accepts `"+5"`, `" 5"` and `"1_000"`.

The limits are there because a client is a stranger. Without them, one that sends a header without an end fills your memory. The one for the body has to be checked before the body arrives, or it protects nothing.

## Afterwards

<details>
<summary>Why can a server not take the result of one read for one request?</summary>

A connection is a stream of bytes without borders. One read can give a part of a request, or the end of one and the beginning of the next.

</details>

<details>
<summary>How does a server know where the body of a request ends?</summary>

By `Content-Length`, or by an encoding that sends the body in chunks with a length each. A pause in the stream says nothing.

</details>

<details>
<summary>What can happen if two servers in a row disagree about the length of a request?</summary>

A part of the body is read as a new request by the second server. An attacker can use this to get a request past the first one.

</details>
