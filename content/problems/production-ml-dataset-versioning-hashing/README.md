---
name: production-ml-dataset-versioning-hashing
title: The same rows in another order
tags: [data-versioning, hashing]
difficulty: Intermediate
---

## Statement

Two teams export the same table. One file begins with the newest row, the other with the oldest, and the columns stand in another order too. The hashes of the two files have nothing in common, but it is the same data. What you want is a fingerprint of the *set of rows*. And when 100 rows are added to 50 million, it should not take a pass over all of them to get the new one.

Both work with a simple idea: hash each row by itself, as a large number, and add the numbers up. A sum does not depend on the order, and it can be continued.

Write

- `row_hash(row)`: `row` is a dictionary from a column to a value (texts, numbers, booleans or `None`). Turn it into a text with `json.dumps(row, sort_keys=True)`, take the SHA-256 of this text in UTF-8, and return it as an integer.
- `fingerprint(rows, start=0)`: the sum of `start` and the hashes of all rows, modulo $2^{256}$, as an integer.
- `without(number, rows)`: the fingerprint that is left when these rows are taken away again.

### Example

```python
a = [{"id": 1, "x": 0.5}, {"id": 2, "x": None}]
b = [{"x": None, "id": 2}, {"x": 0.5, "id": 1}]
print(fingerprint(a) == fingerprint(b), f"{fingerprint(a):064x}"[:16])
more = {"id": 3, "x": 7.0}
print(fingerprint([more], start=fingerprint(a)) == fingerprint([more, *a]))
print(without(fingerprint([more, *a]), [more]) == fingerprint(a))
```

```text output
True 4745d599a22cd9dc
True
True
```

### Rules

- The order of the rows and of the columns has no influence.
- A row that occurs twice counts twice.
- The number 1 and the text "1" are different values, and so are `None` and the text "None".
- `rows` may be a generator and is gone through once.

### Hints

<details>
<summary>Hint 1: from a hash to a number</summary>

`digest()` gives 32 bytes. `int.from_bytes(…, "big")` reads them as one large number. `int(hexdigest, 16)` gives the same.

</details>

<details>
<summary>Hint 2: going back</summary>

In arithmetic modulo $2^{256}$, one can subtract. Python's `%` always returns a number that is not negative, also for a negative one on the left.

</details>

## Theory

### Why not XOR?

Another way to combine numbers without an order is XOR, bit by bit. It has a hole: a number XOR itself is 0. A row that occurs twice would cancel itself, and a table with every row doubled would have the same fingerprint as an empty one. In a sum, two equal rows count as $2h$, which is another number than 0 or $h$.

### How sure is it?

For two different tables, the difference of the two sums would have to be 0 modulo $2^{256}$. For data that nobody has manipulated, that happens with a probability of about $2^{-256}$. Against somebody who wants to deceive you, the sum is weaker than a single hash over everything: with many rows to choose from, one can construct collisions. For the question "did somebody re-export the same data?" it is more than enough.

## Explanation

`sort_keys=True` takes care of the order of the columns. JSON writes `1` and `"1"` differently, and `null` for `None`, so the types stay apart. Python's `str(row)` would work less well: it keeps the order of the columns, and its form is not guaranteed.

One trap is left: `1` and `1.0`. JSON writes them as `1` and `1.0`, so they have different hashes, although Python calls them equal. A column that was read as a float in one export and as an integer in the other changes the fingerprint. Fix the types of the columns before you hash.

With the fingerprints of single days, the one of a month is a sum. Nobody has to read the data again.

## Afterwards

<details>
<summary>How do you compute a fingerprint of a table that does not depend on the order of the rows?</summary>

Hash each row by itself, and combine the hashes with an operation that has no order, such as a sum modulo $2^{256}$. Or sort the rows first.

</details>

<details>
<summary>Why is XOR a bad way to combine the hashes of rows?</summary>

Two equal rows cancel each other. A table in which every row is doubled looks like an empty one.

</details>
