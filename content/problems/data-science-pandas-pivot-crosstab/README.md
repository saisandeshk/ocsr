---
name: data-science-pandas-pivot-crosstab
title: "Better in every group, and worse in all (pivot tables and Simpson's paradox)"
tags: [pandas, statistics]
difficulty: Intermediate
---

## Statement

In 1986, doctors compared two treatments of kidney stones. Treatment A had healed 78 percent of its patients, B 83 percent. Then somebody split the table by the size of the stones. For small ones, A was better. For large ones, A was better, too. Both tables are right. A had mostly been given to people with large stones, who are harder to heal.

A pivot table shows this at once: groups down, treatments across, and in each cell the share of the healed. The last row of it, "all", is the trap, since it mixes groups of different sizes.

Write two functions. `df` has one row for each patient. `group`, `kind` and `hit` are names of columns, and `hit` holds 0 or 1.

- `rates(df, group, kind, hit)` returns a table with one row for each value of `group` and one column for each value of `kind`, both sorted, with the mean of `hit` in each cell. Below them is a row with the name `"all"`: the mean over all rows of this kind.
- `adjusted(df, group, kind, hit)` returns a series with one number for each kind, sorted by name: what its rate would be if it had been given to the same mixture of groups as everybody together. It is the mean of its rates in the groups, weighted with the share that each group has in the whole table.

### Example

```python
import pandas as pd

counts = [("small", "A", 81, 87), ("large", "A", 192, 263),
          ("small", "B", 234, 270), ("large", "B", 55, 80)]
rows = [(size, kind, int(i < healed)) for size, kind, healed, n in counts
        for i in range(n)]
df = pd.DataFrame(rows, columns=["size", "treatment", "healed"])
print(rates(df, "size", "treatment", "healed").round(3))
print(adjusted(df, "size", "treatment", "healed").round(3))
```

```text output
treatment      A      B
size                   
large      0.730  0.688
small      0.931  0.867
all        0.780  0.826
treatment
A    0.833
B    0.779
dtype: float64
```

### Rules

- In a cell without any rows, `rates` has `nan`.
- `adjusted` is only used for tables in which every pair of group and kind occurs.
- The tests allow for rounding, and `df` is not changed.

### Hints

<details>
<summary>Hint 1: the pivot table</summary>

`df.pivot_table(index=..., columns=..., values=..., aggfunc="mean")` makes the upper part. The last row is a `groupby` over the kind alone.

</details>

<details>
<summary>Hint 2: weights that belong to rows</summary>

`df[group].value_counts(normalize=True)` has the share of each group. `table.mul(weights, axis=0)` multiplies each row with its own weight, found by its name.

</details>

## Theory

### A mean of means has weights

The rate of all patients of A is the mean of its two rates, weighted with how many of *its* patients had small and large stones:

$$\frac{87 \cdot 0.931 + 263 \cdot 0.730}{350} = 0.780$$

A has three times as many large stones as small ones, and for B it is the other way round. So the two numbers in the row "all" do not compare two treatments. They compare two treatments *and* two mixtures of patients.

`adjusted` gives both the same mixture. What is left of the difference is the treatment. This is called *standardization*, and countries are compared in the same way: more people die each year in a country with many old people, and that says nothing about its hospitals.

### Which one is right?

The arithmetic cannot say it. Here it is right to split, since the size of the stone was there before the treatment and has decided on it. If the group were something that the treatment causes, for example the blood pressure afterwards, it would be wrong to split by it. One has to know how the numbers came about.

## Explanation

This is known as *Simpson's paradox*. It comes up with acceptance rates of universities, with wages, and with tests of websites when the share of telephones differs between the two versions.

A pivot table in pandas takes the *mean* if one does not say otherwise. If two rows fall into one cell where you expected one, it averages them in silence. `df.pivot` without `_table` raises an error in that case, and is the better choice when each pair should occur once.

`margins=True` adds the row and the column "All". They are calculated from the rows of the table, as here, and are not the means of the cells above.

## Afterwards

<details>
<summary>How can a treatment be better in every group and worse in all?</summary>

It was given mostly to the group that is hard to heal. The overall rate mixes the effect of the treatment with the mixture of the patients.

</details>

<details>
<summary>How can two kinds be compared fairly if their groups have different sizes?</summary>

Take the rate in each group, and weight them for both kinds with the same shares, for example those of all rows together.

</details>
