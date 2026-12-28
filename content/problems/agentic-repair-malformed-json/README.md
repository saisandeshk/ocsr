---
name: agentic-repair-malformed-json
title: An answer that breaks off in the middle (partial JSON)
tags: [streaming, json, agents]
difficulty: Advanced
---

## Statement

A model fills in a form, as JSON, and the user watches: the name is there, then the address, then the first line of the text. For this one has to read JSON that is not finished yet. `{"name": "Ana", "tags": ["new", "vi` is an error for every parser, and a person knows at once what is in it so far. The same happens when an answer reaches its longest length and breaks off.

Write `complete(text)`. It takes the beginning of a correct JSON text and returns the value that is known so far, as Python has it:

- Every list, every object and every text that is still open is closed at the point where the text breaks off.
- A key without its value is left out: neither `{"a": 1, "b` nor `{"a": 1, "b"` nor `{"a": 1, "b":` knows anything of `"b"`.
- A number, `true`, `false` or `null` at the very end may be unfinished. `12` could become `123`, and `tru` is nothing yet. So a value of this kind at the end is left out, unless something comes after it.
- If nothing is known yet, the result is `None`.

### Example

One answer, cut at different places.

```python
text = '{"name": "Ana", "age": 37, "tags": ["new", {"vip": true}]}'
for cut in (3, 12, 22, 25, 26, 39, 53, 56, len(text)):
    print(f"{text[:cut][-12:]:>12} | {complete(text[:cut])}")
```

```text output
         {"n | {}
{"name": "An | {'name': 'An'}
Ana", "age": | {'name': 'Ana'}
", "age": 37 | {'name': 'Ana'}
, "age": 37, | {'name': 'Ana', 'age': 37}
"tags": ["ne | {'name': 'Ana', 'age': 37, 'tags': ['ne']}
, {"vip": tr | {'name': 'Ana', 'age': 37, 'tags': ['new', {}]}
"vip": true} | {'name': 'Ana', 'age': 37, 'tags': ['new', {'vip': True}]}
ip": true}]} | {'name': 'Ana', 'age': 37, 'tags': ['new', {'vip': True}]}
```

### Rules

- `text` is always the beginning of a correct JSON text whose outermost value is a list or an object, or the whole of it.
- A text that breaks off after a backslash, or in the middle of `\u00e9`, is closed before the unfinished sign. Characters outside of the first 65,536, which JSON writes as two such signs, do not occur in this form.
- Spaces and line breaks can stand between the parts.
- Take the parser of Python for what is complete: `json.loads`. The task is to make a complete text out of an incomplete one.

### Hints

<details>
<summary>Hint 1: what is open?</summary>

Go through the text sign by sign and keep a stack of the brackets that have to be closed. Brackets inside of quotes do not count, and a quote after a backslash does not end a text.

</details>

<details>
<summary>Hint 2: where is it safe to cut?</summary>

Remember the last place at which the text could have been closed without a loss. It lies behind each complete value and behind each opening bracket. If the text breaks off anywhere else, go back to that place.

</details>

<details>
<summary>Hint 3: a value or a key?</summary>

In an object, a text in quotes is a key if a colon comes after it. As long as it is not there, one does not know. So behind a text in an object, it is safe only if it is the value: did a colon come before it?

</details>

## Theory

### Safe places

The answer can be cut at a safe place: directly behind `[` or `{`, and behind each value that is finished. There one adds the closing brackets in the reverse order in which they were opened, and has correct JSON. A key, a colon or a comma is no safe place, since something has to come after it.

A text in quotes is special. Its beginning is worth showing, so a text that is still open counts as a value at every one of its signs, if it is a value and not a key.

### What is certain

What was once shown should not change later. A finished value never changes, and an open text only grows. A number at the end is different: `3` can become `37`. Showing it and then changing it is worse than showing it a moment later.

## Explanation

The pass over the text knows two things: which brackets are open, and whether a text in quotes would be a key here. At every safe place it notes the beginning up to there with everything closed, and what was noted last is what counts at the end.

Inside of quotes it goes from sign to sign, and a sign can have one, two or six characters. If there is not enough left for a whole one, the text ends before it. That takes care of the backslashes, without counting any.

Libraries for streaming, such as those that fill a form while a model writes, do the same, mostly with a parser that keeps its state, so that it need not begin at the front for each new piece. For an answer of 2,000 signs, starting over each time is quick enough.

It cannot repair everything. Models also write single quotes, commas at the end, or a sentence before the JSON. The better way against those is to [allow only signs that fit](lm-grammar-constrained-decoding) while the model writes. Breaking off at the longest length remains possible even then.

## Afterwards

<details>
<summary>At which places can unfinished JSON be closed without losing a finished value?</summary>

Behind each finished value and behind each opening bracket. From there one closes all open brackets in the reverse order.

</details>

<details>
<summary>Why should a number at the very end not be shown yet?</summary>

It may be unfinished. A `3` can still become `37`, and what was shown once should not change.

</details>
