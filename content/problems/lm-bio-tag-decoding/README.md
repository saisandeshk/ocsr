---
name: lm-bio-tag-decoding
title: "From a tag per word to whole names"
tags: [nlp, named-entities]
difficulty: Beginner
---

## Statement

To find names in a text, a model gives each word a tag. A name can have several words, so the tag says more than its type: `B-PER` begins the name of a person, `I-PER` is inside of one, and `O` is outside of every name. What you want in the end are the names as a whole, with their type and their place.

Write `decode_bio(tags)`. It takes a list of tags and returns a list of triples `(type, start, end)`. The words of a name are those from `start` up to, but without, `end`, as in a slice.

```text
Ada    Lovelace  met  Charles  Babbage  in  London
B-PER  I-PER     O    B-PER    I-PER    O   B-LOC
0      1         2    3        4        5   6
```

A model tags every word for itself, so the tags need not fit together. An `I-` that has nothing of its own type to go on with begins a name as well.

### Example

The sentence from above, and then a list as a careless model could write it: an `I-ORG` out of nowhere, and right after it an `I-LOC`, which cannot belong to an `ORG`.

```python
tags = ["B-PER", "I-PER", "O", "B-PER", "I-PER", "O", "B-LOC"]
print(decode_bio(tags))
print(decode_bio(["O", "I-ORG", "I-LOC", "I-LOC"]))
```

```text output
[('PER', 0, 2), ('PER', 3, 5), ('LOC', 6, 7)]
[('ORG', 1, 2), ('LOC', 2, 4)]
```

### Rules

- A `B-` always begins a new name, right after another one of the same type too.
- An `I-` goes on with the name before it if both have the same type. Otherwise it begins a new one.
- A name ends before the next `O`, before the next name, or at the end of the list.
- A type can have a hyphen in it: `B-GEO-CITY` has the type `GEO-CITY`.
- The names come in the order of the text. The list of tags stays as it was.

### Hints

<details>
<summary>Hint 1: what you have to remember</summary>

Go through the tags from left to right. At each one you have to know whether a name is open. What two things about the open name will you need when it ends?

</details>

<details>
<summary>Hint 2: only one case goes on</summary>

There is a single case in which nothing happens: an `I-` of the same type as the open name. In every other case an open name ends here. After that, does this tag begin a new one?

</details>

<details>
<summary>Hint 3: a name at the very end</summary>

If the last word belongs to a name, no tag comes after it that would close it. You can close it after the loop. Or you can make sure that one more tag comes. Which tag closes everything?

</details>

## Explanation

The loop carries two things, the type of the open name and where it began. `I-` with the open type is the only case that leaves both alone. For everything else, the open name is written down and the current tag decides what is open next: `B-` and `I-` open a name, `O` opens none.

The extra `"O"` at the end closes a name that runs to the last word. Without it, the lines that close a name stand twice, once in the loop and once after it, and the second copy is the one that gets forgotten. The bug shows only in sentences that end with a name.

`partition("-")` cuts at the first hyphen, so the type keeps its own. For `"O"` there is no hyphen, and the type is empty.

What to do with a stray `I-` is a convention. The program with which most results on names were computed, `conlleval`, begins a name there, as you did. Others drop it, and the same tags then give another score. Names are scored as a whole: the prediction counts only if type, start and end are all right. A model that gets nine of ten tags right can have a much lower share of right names.

## Afterwards

<details>
<summary>What do B, I and O stand for, and why is I alone not enough?</summary>

Begin, inside, outside. With only "inside" and "outside", two names of the same type side by side would look like one.

</details>

<details>
<summary>Why is a model for names scored by whole names and not by tags?</summary>

Most words are outside of every name, so a model that always says `O` gets most tags right and finds nothing.

</details>
