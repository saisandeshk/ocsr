---
name: ensembles-histogram-boosting
title: A few thresholds are enough
tags: [machine-learning, ensembles, gradient-boosting, histograms]
difficulty: Intermediate
---

## Statement

A feature with a million different values offers a million questions, and most of them hardly differ. Does it matter whether an income is compared with 41,213 or 41,214? *Histogram boosting* tries only a few thresholds. It divides the range of a feature into bins, and only the borders between bins can become questions. LightGBM made this way of training known, and it is the usual one today.

Write two functions.

`build_histogram(values, n_bins)` returns the `n_bins + 1` borders of `n_bins` bins of equal width, from the smallest value to the largest.

`find_best_split_histogram(input, labels, n_bins)` returns `(feature, threshold, gain)` for the best question of the form "is the feature at most the threshold?", or `None` if none gains anything. For each feature, only the borders *between* two bins are tried, which makes `n_bins - 1`. The gain is the [information gain](decision-trees-information-gain), and the starter brings `information_gain(parent, left, right)` along.

```text
borders   0       2.5       5       7.5      10
          |--------|--------|--------|--------|
bin           0        1        2        3
                   ^        ^        ^            the three that are tried
```

### Example

The labels change between 3 and 4. With four bins, the nearest borders are 2.5 and 5, and neither parts the labels. With twenty, there is one at 3 exactly, and the row with a 3 goes left.

```python
X = np.array([[0.0], [1.0], [2.0], [3.0], [4.0], [6.0], [8.0], [10.0]])
y = np.array([0, 0, 0, 0, 1, 1, 1, 1])
print(build_histogram(X[:, 0], 4))
for n_bins in (4, 20):
    feature, threshold, gain = find_best_split_histogram(X, y, n_bins)
    print(n_bins, threshold, round(gain, 3))
```

```text output
[ 0.   2.5  5.   7.5 10. ]
4 2.5 0.3
20 3.0 0.5
```

### Rules

- A border with all rows on one side is no question and is passed over.
- If several questions have the same gain, take the first feature, and in it the lowest threshold. Differences below `1e-12` are rounding errors, and a gain below that counts as none.

### Hints

<details>
<summary>Hint 1: borders and bins</summary>

Four bins have five borders. `np.linspace(start, stop, n)` returns `n` evenly spaced numbers, both ends included.

</details>

<details>
<summary>Hint 2: which borders are between two bins</summary>

The first and the last one are the smallest and the largest value. A slice leaves them out.

</details>

<details>
<summary>Hint 3: faster, if you like</summary>

Count once how many rows of each label lie in each bin. The counts to the left of a border are then the running sum over the bins, and the gain follows from the counts alone.

</details>

## Theory

### What it saves

With the counts per bin, the rows are read only once for each feature. After that, the best border is found with `n_bins` steps, whether there are a thousand rows or a hundred million. No sorting is needed. The number of a bin fits into one byte as long as there are at most 256 bins, while a value takes four or eight.

And one more thing is free. A node is divided into two, and the counts of the parent are the sum of the counts of its two children. So it is enough to count in the smaller child. The other one has the rest.

### What it costs

The best threshold is only hit approximately. This hurts less than one would think, since a boosted model has hundreds of trees, and what one of them misses, the next one mends. The rough borders even help a little against learning by heart.

## Explanation

With borders of equal width, one outlier can ruin a feature. If all incomes lie below 100,000 and one is 100 million, then with 100 bins everybody except this one person is in the first bin, and there is no question left that could tell the others apart. Libraries therefore choose the borders so that each bin holds about the same number of rows. LightGBM takes up to 255 bins by default, and `HistGradientBoostingClassifier` in scikit-learn as well.

The solution counts. `np.searchsorted` says in which bin each row lies, `np.add.at` counts, and `cumsum` moves the border. The simple way, with a mask and `information_gain` for each border, gives the same answers and reads the rows once for each border.

## Afterwards

<details>
<summary>What does histogram boosting do to find a question faster?</summary>

It divides each feature into a few hundred bins at most, counts the rows once per bin, and tries only the borders between bins.

</details>

<details>
<summary>Why are bins of equal width a poor choice for incomes?</summary>

A few very large values stretch the range, and nearly all rows fall into the first bin. With bins that hold about the same number of rows, this does not happen.

</details>

<details>
<summary>The counts per bin are known for a node and for its left child. What about the right child?</summary>

They are the difference. So only the smaller child has to be counted.

</details>
