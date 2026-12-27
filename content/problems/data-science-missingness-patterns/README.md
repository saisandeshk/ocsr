---
name: data-science-missingness-patterns
title: Who has the gaps?
tags: [data-cleaning, statistics]
difficulty: Beginner
---

## Statement

In a survey, the income is missing in 12 % of the rows. Filling the gaps with the mean is fine if they are an accident. If mostly older people left the field empty, the filled numbers are wrong in one direction, for exactly this group. So before you fill anything, look at who has the gaps.

Write `gap_report(table, column)`. `table` is a dictionary from the name of a column to an array of $N$ floats, where `nan` is a gap. For every *other* column, compare the rows in which `column` is missing with those in which it is there:

$$d = \frac{\text{mean of the rows with a gap} - \text{mean of the rows without}}{\text{standard deviation of all rows}}$$

Return a dictionary with these numbers. A value near 0 says that the gaps have nothing to do with this column. From about 0.5 on, plus or minus, they do.

### Example

```python
rng = np.random.default_rng(0)
age = rng.normal(45, 15, 5000)
clicks = rng.poisson(20, 5000).astype(float)
income = np.where(rng.random(5000) < age / 400, np.nan, 30 + 0.5 * age)
report = gap_report({"age": age, "income": income, "clicks": clicks}, "income")
print({name: round(d, 2) for name, d in report.items()})
```

```text output
{'age': 0.36, 'clicks': -0.01}
```

### Rules

- The other columns may have gaps of their own. They are left out, column by column: a mean or a standard deviation is taken over the numbers that are there.
- The standard deviation divides by the number of values, as `np.std` does.
- A column that does not scatter, or that has no number at all on one of the two sides, gets `0.0`.
- If `column` itself has no gaps, or nothing but gaps, there is nothing to compare: return an empty dictionary.
- The names come in the order of the table. No warnings from NumPy.

### Hints

<details>
<summary>Hint 1: one mask for all columns</summary>

`np.isnan(table[column])` says for each row whether it has the gap. This mask divides every other column into two sides.

</details>

<details>
<summary>Hint 2: gaps on both sides</summary>

Take the numbers that are there out of each side first, for instance with `side[~np.isnan(side)]`. After that, ordinary means do.

</details>

## Theory

### Three ways to lose a number

- **By accident.** A sensor drops one value in ten, whatever it measures. Then the rows without a gap are a fair sample, and all $d$ are near 0.
- **For a reason that you can see.** Older people leave the income out, and the age is in the table. Then a filling that looks at the age is right again: the mean of people of the same age, or a model.
- **For a reason that you cannot see.** People with a high income leave out the income. The reason is the missing number itself. No column gives it away, and nothing in the data can prove or refute it. Here only knowledge about how the data was collected helps.

The report tells the first from the second. It cannot rule out the third.

### Why divide by the scatter?

A difference of 5 is large for an age and nothing for an income. Divided by the standard deviation, all columns can be compared. The same number is called Cohen's d or the standardized mean difference.

## Explanation

With many rows, even a tiny difference is "significant". That is why the report shows the size of the difference and no p-value. What matters is whether the filled numbers would be off by a lot.

If a column has a large $d$, fill the gaps with its help, and [keep a column that says where the gaps were](math-missing-values). The gap itself often tells the model something.

## Afterwards

<details>
<summary>When is it safe to drop the rows with gaps or to fill in the overall mean?</summary>

When the gaps are an accident: rows with a gap look like rows without one in all other columns, and there is no reason why the missing value itself should cause the gap.

</details>

<details>
<summary>Rich people do not state their income. Can you see this in the table?</summary>

No. The reason is the missing number itself. If other columns depend on the income, they may hint at it, but only knowledge of how the data came about can settle it.

</details>
