---
name: data-science-pandas-assemble-first-look
title: "A table that looks right (a first look at data)"
tags: [pandas, data-cleaning]
difficulty: Intermediate
---

## Statement

The table is loaded, `head()` shows five clean rows, and one begins to calculate. Three days later it turns out that the prices were texts, that `-1` in the column with the ages meant "not given", and that "Rome" and "rome " were counted as two cities. None of this is visible in five rows. All of it can be found in a second, if somebody looks.

Write `suspicions(df)`. It returns a dictionary from the name of a column to a list of what is suspicious about it. Columns without anything are left out. The columns come in the order of the table, and the findings of one column in the order of this list:

| finding | when |
| --- | --- |
| `"constant"` | there is at most one different value |
| `"numbers as text"` | the column holds texts, and `float` can read each of them after all commas have been taken out |
| `"spellings"` | the column holds texts, and at least two different ones are the same after `strip()` and `casefold()` |
| `"a number for missing"` | the column holds numbers, and one of the `CODES` occurs at least twice |

Missing values are not looked at by any of the four.

### Example

```python
import pandas as pd

df = pd.DataFrame({
    "id": [1, 2, 3, 4, 5],
    "city": ["Rome", "Oslo", "rome ", "Lima", None],
    "price": ["12.50", "1,204.00", " 8", "99", "7.25"],
    "age": [34, -1, 27, -1, 51],
    "country": ["IT", "IT", "IT", None, "IT"],
})
print(df.head(2))
for name, found in suspicions(df).items():
    print(name, found)
```

```text output
   id  city     price  age country
0   1  Rome     12.50   34      IT
1   2  Oslo  1,204.00   -1      IT
city ['spellings']
price ['numbers as text']
age ['a number for missing']
country ['constant']
```

### Rules

- `CODES` is given. A column holds numbers if `pd.api.types.is_numeric_dtype` says so. Every other column in the tests holds texts and missing values only.
- A column that has no values at all is `"constant"`, and nothing else.

### Hints

<details>
<summary>Hint 1: begin with what is there</summary>

`values = df[name].dropna()` is what all four rules look at. If it is empty, only the first rule applies.

</details>

<details>
<summary>Hint 2: can it be read?</summary>

`float` raises a `ValueError` for a text that is no number. A small function with `try` that returns `True` or `False` makes the rule one line. `float` takes spaces around a number as they are.

</details>

## Theory

### Why each of the four hurts

- A *constant* column tells a model nothing, and often it is a sign that a filter was applied that nobody has mentioned.
- *Numbers as text* sort as `"10" < "9"`, and their sum is one long text. One bad row in a file of a million is enough for pandas to read the whole column as text.
- *Spellings* turn one city into two groups, and each of them has half of the sales.
- *A number for missing* is the worst, since everything works. The mean of the ages in the example is 22, and that of the three people who gave theirs is about 37.

### Suspicion and proof

The function cannot know whether `-1` is a temperature or a gap. It says where somebody should look. This is the right division of work: the machine goes through all columns without getting tired, and the person who knows the data decides.

## Explanation

Many files come with a description that says how missing values are written. It is the first thing to read, and `pd.read_csv(..., na_values=[-1])` takes care of them at the door. After that, no calculation can stumble over them.

The list could go on: a column in which every value is different is an identifier and no feature. Two columns that always say the same are one. Rows that occur twice are either two sales or one mistake.

Tools that print such a report for a whole table exist. Whoever has written one once knows what to look for in the next table, and that is worth more than the report.

## Afterwards

<details>
<summary>What should one check in a new table before the first calculation?</summary>

Whether numbers were read as texts, whether a number stands for missing values, whether the same thing is spelled in different ways, and whether a column says the same in every row.

</details>

<details>
<summary>Why is -1 for "not given" more dangerous than an empty cell?</summary>

An empty cell is left out of a mean, or causes an error. The -1 is calculated with like any other number, and nobody notices.

</details>
