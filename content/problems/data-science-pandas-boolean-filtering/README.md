---
name: data-science-pandas-boolean-filtering
title: Where have all the rows gone? (filters and missing values)
tags: [pandas, filtering]
difficulty: Intermediate
---

## Statement

A study begins with 5,000 people and ends with 1,900. Each filter in between was one short line, and nobody can say how many rows each of them has cost. The worst is what no one sees: a comparison with a missing value is false. Whoever has not given their age is neither 18 or older nor younger, and disappears without a word.

Write `narrowed(df, steps)`. A step is a triple `(column, how, value)`, for example `("age", ">=", 18)` or `("city", "in", ["Rome", "Oslo"])`. `how` is one of `">="`, `"<="`, `"=="`, `"!="`, `"in"` and `"not in"`.

The steps are applied one after the other. A row stays if it has a value in the column *and* this value fits. The function returns the pair of what is left of the table and a report. The report is a table with one row for each step, named 0, 1, 2 and so on, and these columns:

| column | what it holds |
| --- | --- |
| `step` | the step as a text, such as `age >= 18` |
| `failed` | how many rows had a value that does not fit |
| `missing` | how many rows had no value |
| `left` | how many rows are left after this step |

### Example

```python
import pandas as pd

df = pd.DataFrame({"age": [34, None, 17, 52, 41, None, 28],
                   "city": ["Rome", "Oslo", "Rome", None, "Lima", "Rome", "Oslo"]})
rest, report = narrowed(df, [("age", ">=", 18), ("city", "not in", ["Lima"])])
print(rest)
print(report)
print(len(df[df["age"] >= 18]) + len(df[df["age"] < 18]), "of", len(df))
print(len(df[~df["city"].isin(["Lima"])]))
```

```text output
    age  city
0  34.0  Rome
6  28.0  Oslo
                   step  failed  missing  left
0             age >= 18       1        2     4
1  city not in ['Lima']       1        1     2
5 of 7
6
```

### Rules

- `step` is made with `f"{column} {how} {value}"`.
- Each step looks only at the rows that the steps before have left.
- The rows keep their names and their order. `df` is not changed.
- Without steps, the report has the four columns and no rows.

### Hints

<details>
<summary>Hint 1: three groups in each step</summary>

`there = df[column].notna()` says who has a value. Among those, some fit. What are the other two groups?

</details>

<details>
<summary>Hint 2: six ways to compare</summary>

A dictionary from the sign to a function of a column and a value is shorter than six `if`. `operator.ge` is `>=`, and `isin` does `"in"`.

</details>

## Theory

### Neither, nor

In pandas, `nan >= 18` is `False`, and so is `nan < 18`. The two filters together do not give the whole table, as the example shows: 5 of 7.

With "not equal" it is the other way round. `nan != "Lima"` is `True`, and `~isin(["Lima"])` keeps a row without a city. So the same missing value falls out of one filter and passes the other. SQL decides differently: there, a comparison with a missing value is never true, also not with `<>`.

This is why the function treats all six alike: no value, no pass. And it counts what it has thrown away for this reason, since these rows are something other than those that did not fit.

### What a report is good for

If 40 percent of the rows are lost in one step, and most of them because of missing values, the question is no longer whether the filter is right. It is who does not answer. If those are mostly the older ones, then all results of the study hold for the younger ones only.

## Explanation

The conditions of a filter can be joined with `&` and `|`. They bind more tightly than comparisons do, so `df["a"] > 1 & df["b"] < 5` means `df["a"] > (1 & df["b"]) < 5` and fails. Each comparison needs its brackets.

The order of the steps does not change which rows are left in the end. But it changes the report: a row that would have failed twice is counted in the first step only.

In studies with patients, such a report is a must. It is drawn as a chain of boxes, from everybody who was asked to those who were counted in the end, and beside each arrow stands how many were lost and why.

## Afterwards

<details>
<summary>A table is split with `df[df.age >= 18]` and `df[df.age < 18]`. Why can rows be missing in both?</summary>

A comparison with a missing value is false. Rows without an age are in neither part.

</details>

<details>
<summary>What does `df[df.city != "Lima"]` do with rows that have no city?</summary>

In pandas it keeps them, since a missing value is not equal to anything. In SQL they are lost.

</details>
