---
name: dbdesign-lossless-split
title: Cut a table in two, and lose nothing (lossless join, BCNF)
tags: [databases, design, dependencies, normal forms]
difficulty: Advanced
---

## Statement

In a timetable with the columns course, teacher, room and hour, the teacher of a course stands in every row of that course. So one cuts the table into smaller ones and joins them again when the whole is needed. With the wrong cut, the join returns every old row and some that never existed, and nobody can tell them apart any more. This can be known before a single row is moved: from the rules alone.

A rule is a pair `(left, right)` of two sets of columns: rows that agree in `left` agree in `right`. The functions `closure(columns, rules)` and `rejoin(rows, parts)` are given. `rejoin` cuts rows into the parts and joins them again on the columns that they share.

Write two functions.

- `is_lossless(columns, parts, rules)`: `parts` is a list of sets of columns. Return whether the join of the parts gives back exactly the old rows, for *every* table that obeys the rules. The method is called the *chase*:
    1. Make a grid with a row for each part and a column for each column of the table. A cell gets the number 0 if its column belongs to the part, and otherwise a number that no other cell of this column has.
    2. If two rows agree in all columns of the left side of a rule, they have to agree on its right side. So for each column there, replace the larger of the two numbers by the smaller one, in *all* rows of the grid that have it in this column.
    3. Repeat this until nothing changes. The cut is lossless exactly if a row has only zeros then.
- `split(columns, rules)` cuts until every part is in *Boyce-Codd normal form* (BCNF). A part is in it if each set of its columns determines nothing in the part beyond itself, or the whole part. As long as a part has a set $X$ that breaks this, replace the part by two: all that $X$ determines in it, and $X$ together with the rest. Return the list of the parts.

### Example

```python
names = ("course", "teacher", "room", "hour")
lessons = [
    ("maths", "Ann", "R1", 8),
    ("maths", "Ann", "R2", 9),
    ("physics", "Ann", "R1", 10),
    ("art", "Bob", "R2", 8),
]
rows = [dict(zip(names, lesson)) for lesson in lessons]
rules = [
    ({"course"}, {"teacher"}),
    ({"hour", "room"}, {"course"}),
    ({"hour", "teacher"}, {"room"}),
]
good = [{"course", "teacher"}, {"course", "room", "hour"}]
bad = [{"course", "teacher"}, {"teacher", "room", "hour"}]
for parts in (good, bad):
    print(is_lossless(set(names), parts, rules), len(rejoin(rows, parts)))
print([sorted(part) for part in split(set(names), rules)])
```

```text output
True 4
False 7
[['course', 'teacher'], ['course', 'hour', 'room']]
```

The second cut turns four lessons into seven. Ann teaches two courses at three hours, and after the cut nobody knows which one is when.

### Rules

- The parts together have all columns of the table. A column may be in several of them.
- The left side of a rule has at least one column.
- `split` may choose any $X$ that breaks the condition, so there can be several right results. The order of the parts does not matter. A table that is in BCNF already comes back as the only part.
- What a set of columns determines inside a part is its closure with *all* rules, cut down to the columns of the part. A rule can matter for a part that does not have all of its columns.
- A table has at most ten columns.
- The sets and the rules are not changed.

### Hints

<details>
<summary>Hint 1: what the grid is</summary>

Take one row of the join. It was put together from one row for each part. The grid holds those rows: what is known of them (a zero means "the same value as in the joined row") and what is not. What does it mean if one of them has become all zeros?

</details>

<details>
<summary>Hint 2: applying a rule to the grid</summary>

Compare each pair of rows. If all their numbers on the left side are equal and one on the right side differs, take the smaller and the larger of the two numbers, and go through the whole column. Remember that something has changed, and begin again.

</details>

<details>
<summary>Hint 3: the split calls itself</summary>

Go through the sets $X$ from the smallest ones. With `reach` for the closure of $X$ inside the part, $X$ breaks the condition if `reach` is larger than $X$ and smaller than the part. The two new parts are smaller than the old one, so the function can call itself for both.

</details>

## Theory

### Why the chase is right

If a row of the grid becomes all zeros, then for every legal table the joined row was one of the old rows, because each step was forced by a rule. If the chase ends without such a row, look at the grid itself as a table, with its numbers as values. It obeys all rules, or the chase would have gone on. Cut it into the parts, and each part contains a row of zeros. So the join contains a row of zeros, and the grid does not. Here is a legal table in which a row is invented.

### Two parts

For two parts there is a shorter answer. The two rows of the grid agree exactly in the columns that both parts share. The chase then does what the closure does, and a row fills with zeros if and only if

$$\text{closure}(A \cap B) \supseteq A \quad \text{or} \quad \text{closure}(A \cap B) \supseteq B$$

The shared columns must be a key of one of the two parts. `split` cuts so that $X$ is what both parts share and determines the whole of the first one. So each of its cuts is lossless, and so are all of them together.

## Explanation

A part is tested with the closure under all rules, and not only with the rules whose columns all lie in the part. With $a \to b$ and $b \to c$, the part $\{a, c\}$ still has $a \to c$, though no rule of the list says so. Forgetting this is the usual mistake, and it leaves parts that are not in BCNF.

`split` looks at all sets of columns in the worst case. Nobody knows a method that is always fast: whether a *part* of a table is in BCNF is as hard a question as [SAT](complexity-sat-to-graph). Real tables have few rules, and nobody minds.

In BCNF, each fact stands once, as far as rules of this kind go. There is a price, and the example pays it. The rule "a teacher is in one room at one hour" now has its columns in two tables. The school can enter two courses of Ann in two rooms at the same hour, and neither table alone shows a mistake. To see it, one has to join. With [tables made from a minimal cover](dbdesign-minimal-cover), every rule can be checked in one table, and the pair of teacher and course is stored more often than needed. For some tables no design has both.

`rejoin` never loses an old row. A lossy join is called so because information is lost, and one sees that as *more* rows.

## Afterwards

<details>
<summary>What does it mean that a cut is lossless, and how does one see that it is not?</summary>

For every table that obeys the rules, the join of the parts is the old table. If the cut is lossy, the join has all old rows and additional ones that were never there.

</details>

<details>
<summary>A table is cut into two parts. Which short test says whether that is safe?</summary>

The columns that both parts share have to determine all columns of at least one of the parts.

</details>

<details>
<summary>What can be lost on the way to BCNF, even though the join is lossless?</summary>

A rule can end up with its columns in different tables. Then no single table can check it any more. Third normal form avoids that, and accepts some repetition instead.

</details>
