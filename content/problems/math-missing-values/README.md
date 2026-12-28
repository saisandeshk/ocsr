---
name: math-missing-values
title: Fill the gaps, and say that there were some
tags: [machine-learning, data-cleaning]
difficulty: Intermediate
---

## Statement

In a table about people, the income is missing for every fifth. A model cannot calculate with `nan`, so something has to be put there. The median of the known values is a usual choice. But that the income is *missing* may itself mean something: some people prefer not to say it. If the gap is filled without a trace, this is lost.

So do both. Fill each gap with the median of its column, and add a column for each one that had gaps, with a 1 where the value was missing and a 0 where it was there.

Write the class `Filler`.

- `fit(X)` looks at the training table $(N, D)$ and remembers the median of the known values of each column, and which columns have gaps. It returns the object itself.
- `transform(X)` returns a new table: the $D$ columns with their gaps filled, and then one column for each that had gaps *in the training table*, in the order of the columns.

### Example

```python
nan = np.nan
train = np.array([[1.0, 50.0], [2.0, nan], [3.0, 70.0], [4.0, 90.0]])
filler = Filler().fit(train)
print(filler.transform(train))
print(filler.transform(np.array([[nan, nan], [9.0, 10.0]])))
```

```text output
[[ 1. 50.  0.]
 [ 2. 70.  1.]
 [ 3. 70.  0.]
 [ 4. 90.  0.]]
[[ 2.5 70.   1. ]
 [ 9.  10.   0. ]]
```

### Rules

- New rows are filled with the medians of the *training* rows. The number of columns is always the same, whether the new rows have gaps or not.
- A gap in a column that had none in training is filled as well, and gets no column of its own.
- A column without a single known value in training is filled with 0.
- No table is changed.

### Hints

<details>
<summary>Hint 1: a median that passes over gaps</summary>

`np.median` returns `nan` as soon as one value is missing. There is a relative of it that ignores them. What does it say about a column that is completely empty?

</details>

<details>
<summary>Hint 2: filling every column with its own number</summary>

`np.where(np.isnan(X), medians, X)`: the medians have the shape $(D,)$. Do they line up with the columns?

</details>

<details>
<summary>Hint 3: which columns get a partner?</summary>

Decide it in `fit` and remember the numbers of these columns. `np.isnan(X)[:, columns]` then gives the additional ones.

</details>

## Theory

### Why the median

One millionaire moves the mean of a hundred incomes by ten thousand, and the median not at all. For columns with a few very large values, the median is closer to what is usual.

Neither is a good guess for a single person. All filled values are the same, so the column varies less than it should, and its connection to other columns gets weaker. This is why the second column is worth so much: it tells the model which values not to trust.

### Why values are missing

If a sensor fails now and then, the gaps say nothing. If people with high incomes tend to be silent, the gaps say a lot, and the median of the known ones is too low for them. No calculation can find out from the table alone which of the two it is. One has to know how the data came about.

### Learned from the training rows

If the medians came from all rows, the test rows would have had a say in them. That is a small leak here and a large one with other steps. The rule is always the same: what is *learned* comes from the training rows, and is then *applied* to all.

## Explanation

`np.nanmedian` warns for an empty column and returns `nan`. The solution lets it, without the warning, and puts a 0 in its place.

The additional columns are fixed in `fit`. If `transform` decided by itself, a test table without gaps would have fewer columns, and the model would stop with an error about shapes, or read the wrong ones.

In scikit-learn, this is `SimpleImputer(strategy="median", add_indicator=True)`. Trees such as those of LightGBM need no filling: at each question they learn to which side the missing ones go.

## Afterwards

<details>
<summary>Why add a column that says where a value was missing?</summary>

That it is missing can carry information, and the model should know which values are only a guess.

</details>

<details>
<summary>From which rows do you take the median for filling gaps in the test data?</summary>

From the training rows. The test rows must have no part in anything that is learned.

</details>
