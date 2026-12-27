---
name: txf-llmeng-reading-loss-curves
title: What is this curve telling you?
tags: [training, debugging]
difficulty: Beginner
---

## Statement

A run is over, and there are two curves: the loss on the training rows and the one on the validation rows, one value per epoch. An experienced eye sees at once what to do next. You will write down what this eye looks at.

Write `diagnose(train, val, classes)` for a classifier with cross-entropy. `train` and `val` are arrays of the same length $E \ge 4$. Whoever guesses blindly among $C$ classes has the loss $\ln C$. Return the first word whose condition holds:

1. `"broken"`: one of the values is not finite, or the last training loss is above $1.5 \cdot \ln C$. The learning rate is far too high, or there is a mistake.
2. `"dead"`: the last training loss is within 2 % of $\ln C$. The network says the same for every input.
3. `"overfitting"`: the last validation loss is more than 10 % above the lowest one. The best model was an earlier one.
4. `"still learning"`: the mean of the last quarter of `val` is more than 2 % below the mean of the quarter before. Train longer.
5. `"finished"`: none of these.

A quarter has $\lfloor E/4 \rfloor$ values.

### Example

```python
e = np.arange(20)
curves = {
    "a": (2.3 * 0.8**e + 0.02, 2.3 * 0.8**e + 0.04 * e + 0.3),
    "b": (2.3 * 0.95**e, 2.3 * 0.95**e + 0.1),
    "c": (2.3026 + 5 * (e == 2), np.full(20, 2.3026)),
    "d": (2.3 * 0.5**e + 0.3, 2.3 * 0.5**e + 0.35),
}
for name, (train, val) in curves.items():
    print(name, diagnose(train, val, classes=10))
```

```text output
a overfitting
b still learning
c dead
d finished
```

### Rules

- The conditions are asked in this order, and the first one that holds decides.
- "Within 2 % of $\ln C$" means $|\text{loss} - \ln C| \le 0.02 \ln C$.
- The arrays are not changed.

### Hints

<details>
<summary>Hint 1: one line per word</summary>

Five words, four conditions. Write each as one `if` that returns, from the top to the bottom.

</details>

<details>
<summary>Hint 2: the last two quarters</summary>

With `q = len(val) // 4`, the last quarter is `val[-q:]`. Where does the quarter before it begin and end?

</details>

## Theory

### The one number to know: ln C

If a network gives every class the same probability $1/C$, its cross-entropy is $\ln C$: 2.30 for ten classes, 6.91 for a thousand, 10.8 for a vocabulary of 50,000. A fresh network should start close to it. If it starts at 30, the last layer begins with weights that are too large.

A curve that *returns* to $\ln C$ after a peak has not recovered. The peak has pushed the units to a place where they are always off, or always the same, and the network gives a constant answer. More training does not wake it up.

### Reading the gap

Both curves fall: it learns something that holds elsewhere too. Training falls and validation rises: it learns its rows by heart. Both are flat and high: the model is too small, or the features do not contain the answer. In the last case, this function says `"finished"`. The curve cannot tell you whether 0.35 is good.

## Explanation

The order of the questions matters. A broken run may also look like overfitting, and a dead one like a finished one. So the checks go from "the run is worthless" to "all is well".

The numbers 2 %, 10 % and a quarter are choices. A noisy curve needs milder ones. What counts is that they are fixed and the same for every run. Then a hundred runs can be sorted while you sleep, and you look at the odd ones.

A diagnosis from the curve is a suspicion. The next look goes to [the gradients of each layer](problem-145-detect-vanishing-gradients).

## Afterwards

<details>
<summary>The loss of a classifier with ten classes stands at 2.303 and does not move. What has happened?</summary>

That is ln 10, the loss of somebody who gives all classes the same probability. The network says the same for every input. It is dead, and longer training does not help.

</details>

<details>
<summary>The training loss falls and the validation loss has been rising for some epochs. Which model do you take?</summary>

The one with the lowest validation loss. After that, the network has learned its rows by heart.

</details>
