---
name: enc-schema-evolution
title: The old program and the new one read each other's mail (schema evolution)
tags: [encoding, system-design]
difficulty: Intermediate
---

## Statement

A new version of a program is not everywhere at once. For some minutes, or for weeks in the case of phones, old and new programs run side by side. They send each other messages, and each of them reads what the other one has written. Data in files is even older. So a change to the form of a message is a promise in two directions: the new program understands the old form, and the old program survives the new one.

A *schema* is a dictionary from the *number* of a field to a triple `(name, kind, default)`. The kind is a text such as `"int"` or `"text"`. Programs work with records, dictionaries from names to values. Only the numbers travel: a message is a dictionary from the number to the value.

Write three functions.

- `write(schema, record)` returns the message. Fields that are missing in the record, or that are equal to their default, are left out.
- `read(schema, message)` returns a record with *all* names of the schema. What is missing in the message gets the default. Fields of the message that the schema does not know are put into a dictionary under the name `"?"`, if there are any. `write` puts them back into the message.
- `breaks(old, new, reserved=())` returns the sorted list of the *numbers* at which the new schema breaks the promise. `reserved` contains numbers that were in use in the past and must not be used again. A number is in the list
    1. if both schemas have it with different kinds,
    2. if it is new, and it is in `reserved`,
    3. if it is new, and its name had another number in the old schema,
    4. if it is gone in the new schema, and is not in `reserved`.

### Example

The new program has an additional field, and calls the first one differently. The old one adds a like and saves the message.

```python
old = {1: ("caption", "text", ""), 2: ("likes", "int", 0)}
new = {1: ("title", "text", ""), 2: ("likes", "int", 0), 3: ("place", "text", "")}

message = write(new, {"title": "Snow", "likes": 7, "place": "Oslo"})
record = read(old, message)
print(record)
record["likes"] += 1
print(read(new, write(old, record)))
print(breaks(old, new), breaks(new, old), breaks(new, old, reserved=[3]))
print(breaks(old, {1: ("title", "text", ""), 2: ("place", "text", "")}))
```

```text output
{'caption': 'Snow', 'likes': 7, '?': {3: 'Oslo'}}
{'title': 'Snow', 'likes': 8, 'place': 'Oslo'}
[] [3] []
[2]
```

The place survives, though the old program has never heard of it.

### Rules

- `read` and `write` do not change what they get. Two records never share a value `"?"` that could be changed.
- A default is compared with `==`. A value that is equal to its default is not sent, and the reader puts in the default of *its own* schema.
- Names in a record that the schema does not know, apart from `"?"`, are a `KeyError`.
- A field that has kept its number and its kind may have another name or another default.
- If a number breaks several rules, it is in the list once.

### Hints

<details>
<summary>Hint 1: from names to numbers</summary>

`write` needs the way from a name to its number. Turn the schema around once at the beginning.

</details>

<details>
<summary>Hint 2: three groups of numbers</summary>

Those in both schemas, those only in the old one, those only in the new one. Each rule is about one of these groups.

</details>

## Explanation

Why is each of the four things forbidden?

1. Another kind under the same number: the old program reads a text as a number, or the other way round. With [bytes on the wire](enc-wire-format) this is not even an error. It gives a wrong value.
2. A number that is used again: somewhere there is a file from three years ago, and in it the 3 means something else.
3. A field with a new number under its old name: all old messages have the value under the old number, and the new program finds nothing there. It looks like a harmless tidying up.
4. A number that is given up without a note: nothing is wrong today. But the next person finds a free 3 in the list and takes it. This is why Protocol Buffers have the word `reserved`.

To change a *name* costs nothing, since it does not travel. In JSON it is the other way round. The names travel, so names can never be changed, and numbers do not exist.

A field that is not sent and a field with its default value look the same to the reader. Here lies a trap that this format cannot avoid: "0 likes" and "I do not know how many" become the same. And if a default is changed, messages that are years old suddenly say something new. If the difference matters, one needs a kind that can also be missing.

People forget the way back. That a program *skips* unknown fields is not enough if it saves the message afterward. An old program that throws the field `place` away deletes it for everybody. Protocol Buffers had this error themselves in the first releases of version 3, and it was corrected in 2017.

With these rules, one can also find out who has to be updated first. If only the new program reads old data, readers can go first. If old programs read new data too, any order works, and that is the goal.

## Afterwards

<details>
<summary>What do backward and forward compatible mean?</summary>

Backward: new programs can read what old ones have written. Forward: old programs can read what new ones have written. While a new version is being rolled out, both are needed.

</details>

<details>
<summary>Why may the number of a deleted field not be used again?</summary>

Old messages and old programs still use it with its old meaning. A new field with this number would get wrong values from them.

</details>

<details>
<summary>What must an old program do with fields that it does not know?</summary>

Keep them, and write them back when it saves the message. Otherwise it deletes data that others need.

</details>
