---
name: lm-stop-sequences-streaming
title: Hold back what may be the stop
tags: [language-models, decoding, streaming, strings]
difficulty: Intermediate
---

## Statement

A program that calls a language model can name *stop sequences*. The text ends where one of them begins, and the stop itself is not handed out. With a finished text this is a search. A server that streams has a harder task: it gets the text in pieces and wants to pass each piece on at once, but what it has sent it cannot take back. When its buffer ends in `"\nUs"` and the stop is `"\nUser:"`, these three characters may be the beginning of the stop. It has to hold them back until the next piece tells.

Write two functions.

`truncate_at_stop(text, stops)` returns a pair. If any of the stops is in `text`, it is the text before the one that begins first, and `True`. If none is, the whole text and `False`.

`safe_emit_length(buffer, stops)` is called when no stop is complete in the buffer yet. It returns how many characters from the front can be sent now: all except the longest end of the buffer with which one of the stops begins.

```text
stop      \nUser:
buffer    Fine.\nUs
          ^^^^^          5 characters can go
               ^^^^      \nUs is how the stop begins
```

### Example

A server at work. It sends `Fine`, then the full stop, and waits with the line break. In the third step it is still not sure, in the fourth it is, and in the last one the stop is complete.

```python
stops, buffer = ["\nUser:"], ""
for piece in ["Fine", ".\n", "Use", " a map.\nUs", "er: And"]:
    buffer += piece
    text, hit = truncate_at_stop(buffer, stops)
    n = len(text) if hit else safe_emit_length(buffer, stops)
    print(repr(piece), "sends", repr(buffer[:n]))
    buffer = buffer[n:]
```

```text output
'Fine' sends 'Fine'
'.\n' sends '.'
'Use' sends ''
' a map.\nUs' sends '\nUse a map.'
'er: And' sends ''
```

### Rules

- Several stops may be in the text. The one that begins first counts, wherever it stands in the list of stops.
- A stop that is an empty string is ignored. The list of stops may be empty.
- Only a beginning that is shorter than the stop is held back. A stop that is complete is a matter for the first function.

### Hints

<details>
<summary>Hint 1: the first of several</summary>

`text.find(stop)` gives the place where a stop begins, or -1. The smallest of these places is the cut, and -1 is not a place.

</details>

<details>
<summary>Hint 2: try the ends, longest first</summary>

An end of the buffer with $k$ characters is `buffer[-k:]`. For which $k$ can it be a beginning of some stop? Start with the longest that is possible and go down. The first one that fits is the answer.

</details>

<details>
<summary>Hint 3: when nothing fits</summary>

`buffer[-0:]` is the whole buffer and not the empty end. Let the loop end at 1, and return the full length behind it.

</details>

## Theory

### Why the longest end is enough

A stop that is not complete yet will end somewhere behind the buffer. The part of it that is in the buffer already is an end of the buffer and a beginning of the stop. So the earliest place at which a stop can still come up is where the longest such end begins. Everything before it can go, because no stop can start there any more: one that did would be complete, or a character would have broken it.

Taking a shorter end sends too much. With the stops `abc` and `bd`, the buffer `xxab` ends in `b`, the beginning of `bd`, and in `ab`, the beginning of `abc`. If you hold back only `b` and a `c` comes next, an `a` has already gone out that belonged to the stop.

### Why the pieces do not fit the stops

The model writes tokens, and a token knows nothing of the stops of a caller. `"\nUser:"` may arrive as `"\n"`, `"Us"`, `"er:"`, and a single token such as `".\n"` may hold the end of a sentence and the beginning of a stop. A comparison of the newest token with the list of stops misses both cases.

## Explanation

`str.startswith` does the comparison, and `len(s) > k` keeps the case out in which the end is the whole stop. The loop tries at most as many lengths as the longest stop has characters, so a step costs little, no matter how long the text is. For long stops there is a faster way: the table of the Knuth-Morris-Pratt search gives the length of the longest beginning at each character, without trying.

Servers have the same trouble one level below. A token can end in the middle of a character, since emoji and many letters take several bytes in UTF-8. Those bytes are held back too until the character is complete.

## Afterwards

<details>
<summary>What does a streaming server hold back, and why?</summary>

The longest end of its buffer with which a stop sequence begins. The next piece may complete the stop, and what has been sent cannot be taken back.

</details>

<details>
<summary>Why is it not enough to compare each new token with the stop sequences?</summary>

A stop can be spread over several tokens, and a token can hold the end of the text together with the beginning of a stop.

</details>

<details>
<summary>Two stops are in the text. Where is it cut?</summary>

At the one that begins first in the text. The order of the list of stops does not matter.

</details>
