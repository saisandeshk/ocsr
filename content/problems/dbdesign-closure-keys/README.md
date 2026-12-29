---
name: dbdesign-closure-keys
title: What follows from the rules? Find every key (attribute closure)
tags: [databases, design, dependencies]
difficulty: Intermediate
---

## Statement

A school writes its timetable into one table: which course is taught by which teacher, in which room, at which hour. The school has three rules. A course has one teacher. In one room, at one hour, there is one course. And a teacher is in one room at one hour. Which columns are enough to say which row is meant? Such a set of columns is a *key*, and the rules already decide which keys there are. Most people find one of them and miss the others.

A rule is a pair `(left, right)` of two sets of column names. It says that two rows that agree in all columns of `left` agree in all columns of `right`. One reads it as "`left` determines `right`".

Write two functions.

- `closure(columns, rules)` returns the set of all columns that are determined by the set `columns`: the columns themselves, all that the rules add to them, all that the rules add to those, and so on.
- `keys(columns, rules)`: `columns` is the set of all columns of the table. Return a list with all its keys. A key determines all columns of the table, and stops doing so if any one of its columns is taken away.

### Example

```python
columns = {"course", "teacher", "room", "hour"}
rules = [
    ({"course"}, {"teacher"}),
    ({"hour", "room"}, {"course"}),
    ({"hour", "teacher"}, {"room"}),
]
print(sorted(closure({"course"}, rules)))
print(sorted(closure({"course", "hour"}, rules)))
print([sorted(key) for key in keys(columns, rules)])

columns |= {"student"}
rules.append(({"hour", "student"}, {"room"}))
print([sorted(key) for key in keys(columns, rules)])
```

```text output
['course', 'teacher']
['course', 'hour', 'room', 'teacher']
[['course', 'hour'], ['hour', 'room'], ['hour', 'teacher']]
[['hour', 'student']]
```

The timetable has three keys. Then the students are added, each of whom is in one room at one hour, and a single key is left.

### Rules

- `keys` returns a list of sets, the smaller ones first. Sets of the same size stand in the order of their sorted names: `{"a", "d"}` before `{"b", "c"}`.
- A rule may have the same column on both sides, and the left side may be empty: then its right side is the same in all rows, and belongs to every closure.
- If there are no rules, the only key is the set of all columns.
- The rules only name columns of the table.
- A table can have 24 columns. Among the subsets of such a table, most cannot be a key, for a reason that you can see in the rules. `keys` must not try all $2^{24}$ of them. In the tests, at most ten columns stand on the right side of a rule that does not have them on its left side.
- The sets and the rules are not changed.

### Hints

<details>
<summary>Hint 1: when is a rule ready?</summary>

A rule can be used as soon as its whole left side is in what you have. It may become ready only after another one was used. So how long do you have to go on?

</details>

<details>
<summary>Hint 2: columns that nobody adds</summary>

Take a column that stands on no right side. Which rule could add it to a closure? If none can, what does that say about every key?

</details>

<details>
<summary>Hint 3: the order does the rest</summary>

Begin with the columns that belong to every key, and add the others in groups of 0, 1, 2 and so on, with `itertools.combinations`. If a set contains a key that you have found already, it is not a smallest one. If it does not and determines everything, it is a key.

</details>

## Theory

### Why the closure tells everything

Does "`hour` and `course` determine `room`" follow from the three rules? One could look for a proof, step by step. The closure answers it without a search: the claim follows exactly if `room` is in the closure of `{hour, course}`.

One direction is clear, because each step of the closure is a proof. For the other one, suppose that a column is *not* in the closure $C$ of a set. Then make a table of two rows that agree in all columns of $C$ and differ in all others. Every rule holds in it: if the left side of a rule lies in $C$, so does its right side, or the closure would have gone on. If the left side does not lie in $C$, the two rows differ there, and the rule says nothing. So here is a table that obeys all rules, in which the column is not determined. What is not in the closure does not follow.

### How many keys can there be?

Take $n$ pairs of columns, and let the two in each pair determine each other, like a number and a name that is unique as well. Then a key needs one column of each pair, and it does not matter which: $2^n$ keys for $2n$ columns. So no method can be fast for all tables. For tables that somebody has designed, there are one, two or three.

## Explanation

The loop in `closure` goes over the rules until a whole round adds nothing. With $n$ columns there are at most $n$ rounds, since each one adds a column. A version for large sets of rules counts for each rule how many columns of its left side are missing, and looks at a rule again only when one of them arrives. Its time grows only with the length of the rules.

In `keys`, the columns that no rule adds are the ones that make it fast. Each of them must be in every key, so only the others have to be tried. A rule that has a column on both sides does not add it: that column has to be there before.

A frequent mistake is to stop at the first key. A database needs them all: each key that is not chosen as the primary key should still be declared `UNIQUE`, or two rows can break the rule and nobody notices. In the example, a primary key on hour and room does not stop anybody from putting one teacher into two rooms.

The school's table has another weakness: the teacher of a course stands in every row of the course. What to do about it is asked in [a cover without anything superfluous](dbdesign-minimal-cover) and in [a cut that loses nothing](dbdesign-lossless-split).

## Afterwards

<details>
<summary>What is the closure of a set of columns, and which two questions does it answer?</summary>

All columns that the set determines under the given rules. It says whether a dependency follows from the rules: the right side has to lie in the closure of the left side. And it says whether a set contains a key: its closure has to be the whole table.

</details>

<details>
<summary>A column stands on no right side of a rule. What do you know about the keys?</summary>

It belongs to every one of them. Nothing else can determine it.

</details>

<details>
<summary>Why should a database know all keys of a table and not only the primary one?</summary>

Each of them is a rule of the business. Those that are not declared as unique can be broken by a wrong row without anybody noticing.

</details>
