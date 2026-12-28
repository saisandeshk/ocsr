---
name: production-streaming-assemble-stream
title: A letter that arrives in two pieces (reading a stream)
tags: [streaming, unicode]
difficulty: Advanced
---

## Statement

An answer from a language model comes word by word, as soon as each word is there. Through the wire go bytes, though, and they are cut wherever the network likes: in the middle of a line, and even in the middle of a letter, since an `é` takes two bytes and a smiley four. A program that turns each piece into text by itself shows `Ã©` or crashes, but only sometimes, and never on the machine of the person who wrote it.

The server sends *events*. An event is one or more lines `data: …`, and it ends with an empty line. The data of several such lines belong together, with a line break between them. Lines that begin otherwise are of no interest here. A line ends with `\n`. The last event has the data `[DONE]`.

Write the class `Stream`.

- `feed(piece)` takes the next bytes and returns the list of the data of all events that are complete with it, as texts. What is not complete waits for the next piece.
- `done` is `True` as soon as the event `[DONE]` has come. It is never returned by `feed`, and nothing that comes after it is.

### Example

The same bytes in pieces of three. The `é` and the smiley are cut.

```python
raw = ("data: Caf\u00e9\n\ndata: 1\ndata: 2\n\n"
       ": hello\ndata: \U0001f600\n\ndata: [DONE]\n\n").encode()
stream = Stream()
for i in range(0, len(raw), 3):
    for text in stream.feed(raw[i : i + 3]):
        print(i, repr(text))
print(stream.done)
```

```text output
12 'Café'
27 '1\n2'
48 '😀'
True
```

### Rules

- The bytes are UTF-8, and correct as a whole.
- One space after `data:` belongs to the form and is taken away. Further spaces belong to the data. `data:` without a space is also right.
- An event without a line that begins with `data:` is none, and nothing is returned for it.
- `feed(b"")` returns an empty list. A piece may hold many events, or a single byte.

### Hints

<details>
<summary>Hint 1: where may one cut?</summary>

In UTF-8, the byte of `\n` never occurs inside of another letter. So one can look for the ends of lines or events in the bytes, and turn into text only what is complete.

</details>

<details>
<summary>Hint 2: what waits?</summary>

One `bytes` with everything that has come and is not used yet. After each piece: is there a `\n\n` in it?

</details>

## Theory

### Why UTF-8 can be cut at a line

A byte below 128 stands for one letter of the old ASCII. All bytes of the longer letters are 128 or above, the first one as well as those that follow. So a byte 10 is always a line break, and never a part of something else. This was a design goal: old programs that look for line breaks or slashes in bytes go on working.

### Text and pieces

Whoever wants to show every letter at once, and not wait for the end of a line, needs a decoder with a memory. `codecs.getincrementaldecoder("utf-8")()` keeps the first half of a letter and joins it with the second one.

## Explanation

The bytes are joined first, then cut at the empty lines, and turned into text last. In any other order, something is torn apart.

The end of `split(b"\n\n")` is what waits: either an event that has begun or nothing at all.

This form is called *server-sent events*, and nearly every service for language models uses it. In reality, lines may also end with `\r\n`, and there are fields for the name and the number of an event. With the number, a client that has lost its connection can ask for all that came after it.

On top of it lies a second layer with the same trouble: the arguments of a tool come as pieces of JSON, and no piece can be read alone ([an answer that breaks off](agentic-repair-malformed-json)).

## Afterwards

<details>
<summary>Why must one not turn each piece of a byte stream into text by itself?</summary>

A letter outside of ASCII takes several bytes, and a piece can end in the middle of it. Then both halves are wrong.

</details>

<details>
<summary>Why is it safe to look for a line break in UTF-8 bytes?</summary>

All bytes of longer letters are 128 or above. A byte 10 is always a line break.

</details>
