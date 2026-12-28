---
name: eval-normalized-expected-cost
title: Which model is better depends on a number you do not know yet (cost curves)
tags: [evaluation, decisions]
difficulty: Advanced
---

## Statement

Model A misses few frauds and raises many false alarms. Model B is the other way around. Which one do you take? That depends on how frequent frauds are and on what each mistake costs. You may not know these numbers today, and they will be different next year. So one does not ask for *the* best model. One asks *where* each one is best.

All these unknown numbers fit into one. With the share $p$ of frauds, the cost $c_m$ of a miss and $c_f$ of a false alarm, let

$$s = \frac{p\, c_m}{p\, c_m + (1 - p)\, c_f}$$

It lies between 0 and 1 and says how much of the possible damage comes from misses. The cost of a model with the miss rate $m$ (the share of frauds that it misses) and the false alarm rate $f$ (the share of honest cases that it alarms), measured against the worst case, is then a straight line in $s$:

$$\text{cost}(s) = m \cdot s + f \cdot (1 - s)$$

- `miss_share(p, miss_cost, false_cost)` returns $s$ as a `float`.
- `cost_lines(rates, s)` returns the cost of each model at each place, $(M, S)$. `rates` is $(M, 2)$ with the pairs $(m, f)$, and `s` is $(S,)$.
- `best_ranges(rates)` returns which model is the cheapest where: a list of `(model, from, to)`, in ascending order, that covers $s$ from 0 to 1.

If you want to know when a model is worth anything at all, you put two more into the list that never look at a case: "never alarm", $(1, 0)$, and "always alarm", $(0, 1)$. The function does not add them.

### Example

Models 0 and 1 are the two that never look. Model 3 is better than model 2 only if misses matter a lot. Then a real case: one fraud in a hundred payments, and a miss costs 50 times as much as a false alarm.

```python
rates = np.array([[1.0, 0.0], [0.0, 1.0], [0.4, 0.05], [0.1, 0.3], [0.3, 0.25]])
for model, start, end in best_ranges(rates):
    print(model, round(start, 3), round(end, 3))
s = miss_share(0.01, 50, 1)
print(round(s, 3), cost_lines(rates, np.array([s]))[:, 0].round(3))
```

```text output
0 0.0 0.077
2 0.077 0.455
3 0.455 0.875
1 0.875 1.0
0.336 [0.336 0.664 0.167 0.233 0.267]
```

Model 4 is the best nowhere.

### Rules

- A range is only listed if it is longer than `1e-9`. If several models are equally cheap along a whole range, it belongs to the one with the smallest number.
- Neighboring ranges of the same model are one range.
- The list holds an `int` and two floats in each entry. The first range begins at 0.0, the last one ends at 1.0.
- $0 < p < 1$, and both costs are above 0. `rates` is not changed.

### Hints

<details>
<summary>Hint 1: where can the best model change?</summary>

Only where two lines cross. For models $i$ and $j$, solve $m_i s + f_i (1 - s) = m_j s + f_j (1 - s)$ for $s$. Which crossings are of interest, and what if the lines are parallel?

</details>

<details>
<summary>Hint 2: ask in the middle</summary>

Sort 0, 1 and all crossings between them. Within each piece, no two lines cross, so the cheapest model in its middle is the cheapest in all of it. Then join neighboring pieces with the same model.

</details>

## Theory

### Why one number is enough

The mean cost of a decision is $p\, m\, c_m + (1 - p)\, f\, c_f$. At worst, with every fraud missed and every honest case alarmed, it is $p\, c_m + (1 - p)\, c_f$. Divide the first by the second, and you get $m s + f (1 - s)$. Frequency and prices appear only in $s$. Twice as many frauds have the same effect as misses that are twice as expensive.

### Lines and their lowest edge

Each model is a line from its false alarm rate, at $s = 0$, to its miss rate, at $s = 1$. "Never alarm" runs from 0 to 1, and "always alarm" from 1 to 0. A model is useful where it lies below both. The lowest edge of all lines is what you can reach if you know $s$ and choose accordingly.

## Explanation

Model 4 looks harmless in a table: its miss rate lies between those of models 2 and 3, and so does its false alarm rate. The picture shows that it is always beaten by one of them. A mean over many situations would not have told you that.

At the edges, those win that never look. If frauds are extremely rare and misses cheap, the best thing is not to look at all. Many models in use work in this region, and nobody has checked.

In the last line, $s$ is 0.336: although a miss costs 50 times as much, the rarity of frauds outweighs it, and model 2 with its few false alarms is the right one. Those who look only at the costs would have taken model 3.

This view belongs together with the [ROC curve](evaluation-classification-metrics). A point there is a line here, and the outer edge of the points there becomes the lower edge of the lines here. For the question "what does it cost me?", lines can be read directly. The idea is by Chris Drummond and Robert Holte, who called them *cost curves*.

A model with scores is not one line but many: one for each [threshold](evaluation-threshold-optimization). Its lowest edge shows what it can do if the threshold is moved along with $s$.

## Afterwards

<details>
<summary>Which numbers decide between a model with few misses and one with few false alarms?</summary>

How frequent the positive cases are and how the two costs compare. Both together make one number, the share of the possible damage that comes from misses.

</details>

<details>
<summary>What does a model look like in a cost curve?</summary>

A straight line from its false alarm rate at the left to its miss rate at the right.

</details>

<details>
<summary>How do you see that a model is worse than no model?</summary>

There, its line lies above "never alarm" or "always alarm".

</details>
