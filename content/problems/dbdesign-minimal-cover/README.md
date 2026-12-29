---
name: dbdesign-minimal-cover
title: From a messy list of rules to good tables (minimal cover, third normal form)
tags: [databases, design, dependencies, normal forms]
difficulty: Advanced
---

## Statement

You ask the people of a library how their data hang together, and write down what they say. The list says some things twice, some with conditions that are not needed, and some that follow from others. If you make a table for each rule, you get far too many, and the same fact stands in several of them. First remove all that is superfluous. The tables can then be read from what is left.

A rule is a pair `(left, right)` of two sets of column names: rows that agree in `left` agree in `right`. The functions `closure(columns, rules)` and `keys(columns, rules)` are given.

Write two functions.

- `minimal_cover(rules)` returns a list of rules that says exactly the same as `rules`, with nothing superfluous:
    1. Every right side has a single column, which is not on the left side.
    2. No column can be taken from a left side. (It can be taken away if the rule still follows from the list without it.)
    3. No rule follows from the others.
- `third_normal_form(columns, rules)` returns a list of tables, each the set of its columns:
    1. Take the minimal cover. All rules with the same left side make one table: the left side and all of their right sides.
    2. A table whose columns all lie in another one goes.
    3. If no table contains a key of the whole table `columns`, add one more table that consists of a key.

### Example

```python
said = [
    ({"loan"}, {"reader", "copy", "day", "name"}),
    ({"loan", "reader"}, {"day"}),
    ({"reader"}, {"name", "town"}),
    ({"copy"}, {"book", "shelf", "title"}),
    ({"copy", "book"}, {"author"}),
    ({"book"}, {"title", "author"}),
]
cover = minimal_cover(said)
print(sum(len(right) for left, right in said), len(cover))
for left, right in sorted(cover, key=str):
    if left == {"copy"} or left == {"loan"}:
        print(sorted(left), "->", sorted(right))
columns = set().union(*(left | right for left, right in said))
for table in sorted(third_normal_form(columns, said), key=sorted):
    print(sorted(table))
```

```text output
13 9
['copy'] -> ['book']
['copy'] -> ['shelf']
['loan'] -> ['copy']
['loan'] -> ['day']
['loan'] -> ['reader']
['author', 'book', 'title']
['book', 'copy', 'shelf']
['copy', 'day', 'loan', 'reader']
['name', 'reader', 'town']
```

Thirteen statements become nine. The title does not belong to the copy, and the name does not belong to the loan. Four tables are left: one for loans, one for readers, one for copies and one for books.

### Rules

- There can be several minimal covers, and any one of them is right. The order of the rules and of the tables does not matter either. In step 3 any key will do.
- Each left side has at least one column.
- A rule whose right side lies in its left side says nothing, and leaves nothing in the cover. No rule stands twice in the cover.
- If two left sides are different sets, they make different tables, even if they determine each other.
- Columns that no rule names appear in the result of `third_normal_form` too. Step 3 brings them, since they belong to every key.
- The sets and the rules that are passed in are not changed.

### Hints

<details>
<summary>Hint 1: one question for steps 2 and 3</summary>

"Does this rule follow from that list?" can be answered with one call of `closure`. For a column on the left, ask it about the rule without that column and the *whole* list. For a rule, ask it about the rule itself and the list *without* it.

</details>

<details>
<summary>Hint 2: the order of the steps</summary>

Try the three rules `a, b -> c`, `a -> b` and `c -> b`. None of them follows from the other two. But `b` can go from the first left side. Look at the second rule again after that.

</details>

<details>
<summary>Hint 3: one at a time</summary>

Two rules may each follow from the rest, but only because the other one is still there. So take a superfluous one away at once, and ask about the next one with the shorter list.

</details>

## Theory

### Why these tables are good

In third normal form, a column that belongs to no key depends on a key of its table and on nothing else. Suppose that a table made from the left side $X$ contained a rule $Y \to a$ that breaks this: $Y$ does not contain a key of the table, and $a$ belongs to none. Since $a$ is not in $X$ (which is a key of this table), it stands there because of a rule $X \to a$ in the cover. But $X \to Y$ and $Y \to a$ give $X \to a$ without that rule. (To use it on the way from $Y$ to $a$, one would need all of $X$ first, and then $Y$ would contain a key.) So the rule would be superfluous, and the cover has nothing superfluous.

So the work is done by the cover. With the original list, the name of the reader would stand in the table of the loans, once for each loan.

### Why a table with a key is needed

The tables have to give back the original rows when they are joined. If one of them contains a key $K$ of the whole table, the join can start there: each row of it finds its partners by the rules, since everything follows from $K$. Without it, nothing says which of the pieces belong together. Take a table of students and courses with the rules "a student has a name" and "a course has a room". The two tables of students and of courses do not say who takes what. The third one, with student and course, does.

## Explanation

Each step asks the closure, and the list that it is asked about is the point where mistakes happen. For a left side, the rule itself stays in the list: the question is whether the *shorter* rule says more than all of them together, and it does not if it follows. For step 3 the rule has to be out of the list, or it would follow from itself.

Step 2 comes before step 3. In the example of the second hint, a shorter left side makes a rule superfluous that was needed before. In the other order one would keep it.

The result has a property that one can miss at first: every rule of the cover lies within a single table. So each can be checked there, by declaring a key, without looking at another table. The way over [cuts that lose nothing](dbdesign-lossless-split) gives tables with even less repetition, and it can tear a rule apart. In the timetable of [the problem on keys](dbdesign-closure-keys), where a teacher is in one room at one hour, one has to choose between the two.

This method is by Philip Bernstein, from 1976. People who design tables rarely run it as a program. They draw entities and relationships, and arrive at nearly the same tables. It is worth running when you inherit one wide table and a list of rules.

## Afterwards

<details>
<summary>What are the three conditions of a minimal cover?</summary>

One column on each right side, no column on a left side that could go, and no rule that follows from the others. It says the same as the original list.

</details>

<details>
<summary>How does one test whether a rule is superfluous?</summary>

Take it out of the list and compute the closure of its left side with the rest. If its right side is in there, the rule follows from the others.

</details>

<details>
<summary>Why does the method add a table with a key if none of the others has one?</summary>

Otherwise nothing says which rows of the pieces belong together, and the join of the pieces gives more rows than there were.

</details>
