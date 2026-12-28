---
name: db-sql-concat
title: One gap erases the whole label
tags: [sql, text, null]
difficulty: Beginner
---

## Statement

For a parcel, the address is put together into one line: the street, then something extra if there is anything, such as the floor, then the city, with a comma and a space in between. Most people have nothing extra to say, and then the column `extra` is NULL.

Write a query that gives one `label` for each address.

### Example

```text output
+---------------------------------+
| label                           |
+---------------------------------+
| Elm Road 4, 2nd floor, Oslo     |
| Mill Lane 12, Bergen            |
| Harbor Street 1, c/o Berg, Voss |
| Church Square 9, Oslo           |
+---------------------------------+
```

### Rules

- Without an `extra`, there is one comma, not two.
- `extra` is NULL or a text with at least one character. The other columns are never empty.
- The labels come in the order of the `id`.

### Hints

<details>
<summary>Hint 1: gluing</summary>

`a || b` puts two texts together. What comes out if `b` is NULL? Try it with the second address.

</details>

<details>
<summary>Hint 2: the comma belongs to the extra</summary>

Glue `', '` and the `extra` together first. This little piece is NULL exactly when the comma is not wanted either. `COALESCE(x, '')` turns NULL into an empty text.

</details>

## Theory

### NULL goes through everything

What is "Mill Lane 12, " followed by an unknown text? An unknown text. So `||` gives NULL as soon as one side is NULL, in the same way as `+` does with numbers. A single gap makes the whole line disappear.

This can be put to use. `', ' || extra` is NULL if and only if `extra` is NULL. The comma vanishes together with the thing that it introduces, and `COALESCE` turns the rest into nothing.

## Explanation

If you write `COALESCE(extra, '')` alone and leave the comma outside, you get `Mill Lane 12, , Bergen`. The separator has to be inside.

There is a function for exactly this: `concat_ws(', ', street, extra, city)`. The name means "with separator", and it leaves out what is NULL. PostgreSQL has it, and SQLite since version 3.44.

`concat(a, b)` without a separator takes NULL for an empty text in PostgreSQL and in SQLite. In MySQL, `CONCAT` gives NULL, and `||` means "or" there. Oracle goes the other way and treats an empty text as NULL everywhere. When you move a query to another system, the texts are the place to look.

A label is for people. Do not store it, and do not compare labels to find equal addresses: `'a' || 'bc'` and `'ab' || 'c'` are the same text.

## Afterwards

<details>
<summary>What does 'Oslo' || NULL give?</summary>

NULL. Gluing something unknown to a text gives an unknown text.

</details>

<details>
<summary>How do you add an optional part together with its comma?</summary>

`COALESCE(', ' || part, '')`. If the part is NULL, so is the comma, and both become an empty text.

</details>
