---
name: dbdesign-data-says-no
title: Data can say no, and never yes (functional dependencies)
tags: [databases, design, dependencies]
difficulty: Beginner
---

## Statement

A shop keeps the city of each customer next to the postal code. Is that necessary, or does the code say it already? If two customers with the same code always live in the same city, the code *determines* the city, and one small table of codes and cities would do. Such a rule is called a *functional dependency*, and the whole design of tables is built on them.

A program can look for such rules in the rows that are there. What it finds has to be read with care, and this problem shows why.

A table is a list of rows, and a row is a dictionary from column names to values. Write two functions.

- `counterexample(rows, left, right)`: `left` and `right` are lists of columns. Look for two rows that have the same values in all columns of `left` and differ in at least one column of `right`. Return their numbers as a tuple `(i, j)` with `i < j`. If there are several such pairs, return the one with the smallest `j`, and among those the one with the smallest `i`. Return `None` if there is none.
- `determinants(rows, column)` returns the sets of other columns for which no counterexample is there, so that they may determine `column`. Return only the smallest ones: a set is left out if a part of it is enough already. Each set is a tuple of names.

### Example

```python
names = ("name", "code", "city", "age")
people = [
    ("Ann", 5600, "Vienna", 31),
    ("Bob", 5600, "Vienna", 45),
    ("Cleo", 8010, "Graz", 27),
    ("Dan", 1200, "Vienna", 38),
    ("Ann", 8010, "Graz", 52),
]
rows = [dict(zip(names, p)) for p in people]
print(counterexample(rows, ["code"], ["city"]))
print(counterexample(rows, ["city"], ["code"]))
print(determinants(rows, "city"))
rows.append(dict(name="Eve", code=8010, city="Graz", age=31))
print(determinants(rows, "city"))
```

```text output
None
(0, 3)
[('code',), ('age',)]
[('code',), ('name', 'age')]
```

The code determines the city, as expected. In five rows the age does it too, because all five have different ages. One more person, and that is over. What takes its place, the name together with the age, was never a rule of the shop either.

### Rules

- `None` is a value like any other here: two rows that both have `None` in a column agree in it.
- `left` may be empty. All rows agree on nothing, so `counterexample(rows, [], right)` finds the first row that differs from row 0.
- `determinants` returns a list. Shorter tuples come first. The names in a tuple stand in the order of the columns in the first row, and tuples of the same length in the order in which `itertools.combinations` gives them.
- If `column` has the same value in all rows, the empty tuple is enough, and the result is `[()]`. The same holds for a single row.
- All rows have the same columns. `determinants` gets at least one row. If no set of columns is enough, it returns an empty list.
- `counterexample` must not compare every pair: there can be 100,000 rows.
- The rows are not changed. All values can be keys of a dictionary.

### Hints

<details>
<summary>Hint 1: what do you have to remember of a row?</summary>

You go through the rows once. For a new row you want to know whether an earlier one had the same values on the left. Which kind of collection answers that in one step, and what do you store in it?

</details>

<details>
<summary>Hint 2: one earlier row is enough</summary>

If several earlier rows agree on the left and there was no counterexample among them, they also agree on the right. So it is enough to compare with the first of them. That is also the smallest `i`.

</details>

<details>
<summary>Hint 3: only the smallest sets</summary>

Go through the sets of columns from the shortest to the longest. Before you test one, look whether it contains one that you have found already. `set(a) <= set(b)` asks whether all of `a` lies in `b`.

</details>

## Theory

### How long does an accident last?

A column whose values are all different determines every other column: there are no two rows that agree in it, so nothing can speak against it. In a small table that happens all the time. Take the birthday, one of 365 days. In a table of 23 people, the chance that all birthdays differ is

$$\prod_{k=0}^{22} \left(1 - \frac{k}{365}\right) = 0.493$$

So in about half of all such tables, the birthday determines the name, the city and everything else. With 60 people the chance is 0.6 %.

A counterexample is final, whatever comes later. A dependency without a counterexample has only not been refuted yet. Whether it is a *rule* cannot be read from the rows. Somebody who knows the business has to say whether two customers with the same code can ever live in different cities.

## Explanation

A dictionary from the values on the left to the number of the first row with them makes one pass enough. In SQL the same question is a `GROUP BY` on the left side with `HAVING count(DISTINCT city) > 1`. There is a trap in it: `count(DISTINCT …)` leaves out `NULL`, so a group with one city and one missing city counts as one, and the contradiction is not seen.

A frequent mistake is to test `determinants` for every set of columns and then remove the large ones. That works, and for 20 columns it means half a million tests. Going from small to large and skipping what contains an answer saves most of them if there are short answers.

Programs that search large tables for dependencies exist, and they are useful in two ways. They give a list of questions to ask, and they find the rows that break a rule that everybody believed in. Real codes break the one in this example: some postal codes cover two towns.

What to do with the rules, once somebody has confirmed them, is the subject of [closures and keys](dbdesign-closure-keys).

## Afterwards

<details>
<summary>What does "the code determines the city" say, and what does it take to refute it?</summary>

Any two rows with the same code have the same city, in every state that the table can ever have. Two rows with the same code and different cities refute it.

</details>

<details>
<summary>Why can a program not find the functional dependencies of a table by looking at the rows?</summary>

It sees only that no counterexample is there yet. A column whose values happen to be all different determines everything, and the next row can end that. Only somebody who knows the rules of the business can say yes.

</details>
