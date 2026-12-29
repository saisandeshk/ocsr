---
name: sys-short-reads
title: read gives you less than you asked for (short counts)
tags: [input and output, buffering, networks]
difficulty: Intermediate
---

## Statement

You ask `read` for 1,000 bytes from a network connection, and you get 312. That is no error. The rest has not arrived yet, or the kernel had only that much at hand. A program that does not expect this works on the desk of its author, where everything is a file, and fails in the network. So nobody uses `read` directly: there is a small layer above it that asks again.

`read` is a function here. `read(n)` returns between 1 and `n` bytes, or `b""` at the end of the input. It can also raise an `InterruptedError`, when a signal has come in between. Then nothing was read, and one asks again.

Write a function and a class.

- `read_exactly(read, n)` returns `n` bytes, or fewer if the input ends before.
- `Reader(read, size=8192)` has a buffer, so that `read` is called rarely. `exactly(n)` returns `n` bytes, or fewer at the end. `line(limit=8192)` returns the bytes up to the next newline, together with it, but at most `limit` bytes. Without a newline before the end it returns what is left, and `b""` at the end.

### Example

A source that hands out pieces of 1 to 7 bytes, and the calls that are needed.

```python
data = b"GET / HTTP/1.1\r\nLength: 5\r\n\r\nhello"
pieces = [data[i : i + 7] for i in range(0, len(data), 7)]
calls = []

def read(n):
    calls.append(n)
    return pieces.pop(0) if pieces else b""

reader = Reader(read, size=100)
print(reader.line(), reader.line(), reader.line())
print(reader.exactly(5), reader.exactly(5))
print(calls)
```

```text output
b'GET / HTTP/1.1\r\n' b'Length: 5\r\n' b'\r\n'
b'hello' b''
[100, 100, 100, 100, 100, 100]
```

### Rules

- `read_exactly` has no buffer. It must not take more from the input than `n` bytes, so it never asks for more than are missing. For `n = 0` it calls nothing.
- `Reader` always calls `read(size)`, and only when the buffer cannot answer the question. If the line or the `n` bytes are already in the buffer, `read` must not be called: on a connection it could wait forever for bytes that nobody sends.
- `line` and `exactly` can be mixed. Every byte is returned exactly once.
- A line that is longer than `limit` comes in pieces: the next call goes on behind the last byte that was returned. `limit` is at least 1.
- `read` may return `b""` and is then not called again: the end stays the end.
- A line can have 5 million bytes and arrive in small pieces, and `limit` can be as large. The time has to grow with the number of bytes, and not with its square.

### Hints

<details>
<summary>Hint 1: one place that calls read</summary>

The question "what if it is interrupted" has the same answer everywhere. Write a small function that calls `read` until there is no `InterruptedError`, and use it in all places.

</details>

<details>
<summary>Hint 2: three reasons to stop</summary>

`line` stops when a newline is in the buffer, when the buffer holds `limit` bytes, or at the end of the input. In which of the three cases do you have to call `read` again?

</details>

<details>
<summary>Hint 3: do not search twice</summary>

If 4 million bytes without a newline are already in the buffer, and 1,000 new ones arrive, where can the newline be? A `bytearray` grows at its end without being copied, and `find` takes a start.

</details>

## Explanation

Two rules make the class correct. The first: call `read` only when it is needed. A buffer that is always filled "to be on the safe side" works with files. On a connection, the other side has sent its line and waits for the answer, and you wait for more bytes. Both wait forever.

The second: whatever `read` has given beyond the question stays in the buffer. That is why one has to stay with one `Reader` for a connection. Whoever makes a new one for each line loses everything that the old one had read ahead. For the same reason you cannot mix it with direct calls of `read`.

Without the buffer, `line` would have to ask for single bytes, since it does not know where the newline is. Each question would be a system call, which costs a few hundred times as much as copying a byte.

`limit` is a protection. A client that sends bytes without a newline would fill your memory otherwise.

In C the same functions are called `readn` and `readline` in many books. In Python, `socket.makefile("rb")` gives you such a reader, and for files, `open` does. Since version 3.5 Python repeats interrupted calls itself.

For `write` the same holds: it can take fewer bytes than you gave it, and you have to go on with the rest.

## Afterwards

<details>
<summary>For which reasons can read return fewer bytes than asked for?</summary>

The end of the file is near, the network or the pipe has only that much at the moment, or a terminal gives one line. Only 0 bytes mean the end.

</details>

<details>
<summary>Why must a buffered reader not ask for more when it already has a complete line?</summary>

The other side may wait for an answer to this line before it sends anything else. Then the read never returns, and both sides wait.

</details>

<details>
<summary>What goes wrong if two buffered readers use the same connection?</summary>

The first one has read ahead and keeps these bytes in its own buffer. The second one never sees them.

</details>
