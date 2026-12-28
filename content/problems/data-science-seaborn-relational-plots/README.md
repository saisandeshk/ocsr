---
name: data-science-seaborn-relational-plots
title: A line, and how sure it is (mean with a band)
tags: [visualization, matplotlib, statistics]
difficulty: Intermediate
---

## Statement

Somebody has trained a model with twenty seeds and draws the mean of the twenty curves. Is the bump at step 30 real, or was it one of the twenty? A line alone does not say it. A band around it does, if one knows what it means: how far the single runs lie from each other, or how well the mean is known? The second band is less than half as wide, and people often draw it without a word.

![Twenty runs, their mean with the spread of the runs, and with the uncertainty of the mean](plot.svg)

`runs` has the shape $(R, T)$: a row for each of $R$ runs, a column for each step. With the standard deviation $s$ of the runs at a step (divided by $R - 1$), there are two bands around their mean $m$:

$$m \pm s \quad \text{(spread)} \qquad\qquad m \pm 2 \cdot \frac{s}{\sqrt R} \quad \text{(uncertainty of the mean)}$$

Write two functions.

- `band(runs, kind)` returns `(mean, low, high)`, each of shape $(T,)$, for the kind `"spread"` or `"mean"`.
- `draw_band(ax, x, runs, kind)` draws the mean as a line and the band with `ax.fill_between`, with `alpha=0.25`. The label of the band says what it is: `"runs: mean ± 1 std"` for `"spread"` and `"mean ± 2 std errors"` for `"mean"`, and there is a legend.

### Example

With three runs, the second band is even wider than the first. With 90 runs that scatter in the same way, it is much narrower.

```python
import matplotlib.pyplot as plt

runs = np.array([[9.0, 6.0, 5.0], [11.0, 6.0, 3.0], [10.0, 9.0, 4.0]])
for kind in ("spread", "mean"):
    mean, low, high = band(runs, kind)
    print(kind, mean, low.round(2), high.round(2))
many = np.tile(runs, (30, 1))
print((band(many, "spread")[2] - many.mean(axis=0)).round(2),
      (band(many, "mean")[2] - many.mean(axis=0)).round(2))
fig, ax = plt.subplots()
draw_band(ax, np.arange(3), runs, "mean")
print([t.get_text() for t in ax.get_legend().get_texts()])
```

```text output
spread [10.  7.  4.] [9.   5.27 3.  ] [11.    8.73  5.  ]
mean [10.  7.  4.] [8.85 5.   2.85] [11.15  9.    5.15]
[0.82 1.42 0.82] [0.17 0.3  0.17]
['mean ± 2 std errors']
```

### Rules

- $R$ is at least 2.
- Only the band has a label, so the legend has one entry.

### Hints

<details>
<summary>Hint 1: over which axis?</summary>

The mean is taken over the runs, and one number is left for each step. That is `axis=0`.

</details>

<details>
<summary>Hint 2: divided by R - 1</summary>

`runs.std(axis=0, ddof=1)`. NumPy divides by $R$ if one does not say anything, and with three runs this makes a difference of 22 percent.

</details>

## Theory

### Two questions, two bands

*Spread*: "If I start one more run, where will it be?" More runs do not make this band narrower. They only make it more exact.

*Uncertainty of the mean*: "If I repeated all of it, where would the mean be?" Its width falls with $\sqrt R$. With 90 runs in place of 3 it is less than a fifth as wide, as the example shows, and the runs scatter as much as before.

For "is method A better than B?", the second one counts. For "can I rely on a single training?", the first one does. A picture that does not say which one it shows says nothing.

### Two standard errors are too few for three runs

The factor 2 gives about 95 percent if there are many runs. With few, the standard deviation is itself only a guess, and the right factor is larger: 4.3 for three runs, 2.8 for five, 2.3 for ten. These numbers come from Student's t distribution. So a band from three seeds is far more certain of itself than it should be.

## Explanation

seaborn's `lineplot` draws a band without being asked. It is the 95 percent interval of the *mean*, found by drawing the runs again and again with replacement. Many pictures in papers have been made with it, and few of them say what the band is.

With five runs, there is an honest picture that needs no statistics: draw all five as thin lines, and the mean as a thick one. The reader sees that one of them has collapsed at step 30, which no band can show.

A band that is symmetric can reach where no value can be, such as below 0 for an error. Then one can take the lowest and the highest run, or quantiles.

## Afterwards

<details>
<summary>A curve is drawn with a band around it. Which two things can the band mean?</summary>

How far single runs lie from each other, or how exactly the mean is known. The second gets narrower with more runs, the first does not.

</details>

<details>
<summary>Why is mean ± 2 standard errors too narrow for three runs?</summary>

With three values, the standard deviation is itself uncertain. The right factor for 95 percent is 4.3 then, and only for many runs about 2.

</details>
