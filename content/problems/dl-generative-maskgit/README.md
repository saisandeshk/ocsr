---
name: dl-generative-maskgit
title: First what you are sure of (MaskGIT)
tags: [generative-models, transformers, sampling]
difficulty: Advanced
---

## Statement

If a picture is a [row of numbers from a dictionary](dl-generative-vq-vae), a model can write it like a text, one number after the other. For 256 numbers, that is 256 calls of the network. MaskGIT needs eight. It starts with all places empty and guesses *all of them at once*. Then it keeps only the guesses of which it is most sure, and guesses the rest again, now with those in view.

A row of $n$ places holds numbers from $0$ to $V - 1$, and $-1$ where nothing stands yet. `predict(tokens)` is the network. It takes such a row, $(n,)$, and returns the probabilities of all numbers for every place, $(n, V)$.

- `left_open(open_places, steps)` returns a list with how many places are still open after each of the steps $k = 1, \dots, \text{steps}$, if $m$ places are open at the start:

$$\left\lfloor m \cdot \cos\left( \frac{\pi}{2} \cdot \frac{k}{\text{steps}} \right) \right\rfloor$$

- `fill(predict, tokens, steps, rng)` returns the finished row, $(n,)$. In each step, call `predict` once with the row as it is. Then draw a number for every place: the first one at which the running sum of the probabilities is greater than $u$, with `u = rng.random(n)`. The *confidence* of a place is the probability of the number that was drawn there. Of the open places, fill those with the highest confidence, as many as it takes to get down to the count from `left_open`.

`knows(pictures, V)` is there for you: a network that knows a few finished rows, $(P, n)$. It looks for those that fit what stands already, and says how often each number occurs in each place among them.

### Example

Two pictures of 12 pixels, one the opposite of the other. How many of 2,000 results are one of the two, and not a mixture?

```python
pictures = np.array([[0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1],
                     [1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0]])
network, rng = knows(pictures, V=2), np.random.default_rng(0)
for steps in (1, 2, 3, 4):
    rows = [fill(network, np.full(12, -1), steps, rng) for _ in range(2000)]
    whole = np.mean([(row == pictures).all(axis=1).any() for row in rows])
    print(steps, left_open(12, steps), f"{whole:.1%}")
print("".join(".#"[v] for v in fill(network, np.full(12, -1), 1, rng)))
```

```text output
1 [0] 0.1%
2 [8, 0] 14.1%
3 [10, 6, 0] 50.1%
4 [11, 8, 4, 0] 100.0%
#...##.#...#
```

### Rules

- Numbers that stand in `tokens` at the start are never changed. `left_open` counts the open places only.
- If several places have the same confidence, the one further left is filled first.
- `rng.random(n)` is called once in each step, also for the places that are filled already.
- `tokens` is not changed: return a new row.

### Hints

<details>
<summary>Hint 1: drawing for all places at once</summary>

`np.cumsum(p, axis=1) > u[:, None]` gives a row of `False, False, True, True` for each place. `argmax` finds the first `True`.

</details>

<details>
<summary>Hint 2: the best among the open ones</summary>

First collect the open places with `np.flatnonzero(tokens < 0)`. Sort *these* by their confidence, with `np.argsort(-..., kind="stable")`. How many of them are filled in this step?

</details>

## Theory

### Why not fill everything at once?

In the example, each place is 0 or 1 with the same probability as long as nothing stands there. That is right for each place alone, and wrong for all together: the places have to agree. Twelve independent coins give one of the two pictures with the probability $2 / 2^{12} = 0.05\%$.

With two steps, four places are filled in the first one, by four coins. They agree with one of the pictures with the probability $2 / 2^4 = 12.5\%$, and after that the rest is certain. With three steps, two coins fall: 50%. With four steps, the first step fills a single place. It decides everything, and the second place already knows what the first one says.

This is the price for speed in every model that writes several things at once: what is written in the same step does not know of each other.

### Few at first, many at the end

The cosine starts flat: 251, 236, 212, 181, 142, 97, 49, 0 for 256 places and 8 steps. At the start nearly nothing is known, and each guess is a risk. At the end most places are settled by their neighbors, and dozens can be filled at once.

## Explanation

The confidence is that of the number that was *drawn*, not of the best one. If an unlikely number was drawn, it has a low confidence and is thrown away in this step.

"The surest first" has a side effect. Where the sky is blue in nearly every picture, blue is filled first, again and again, and rare pictures become rarer than they should be. MaskGIT therefore adds some random numbers to the confidences, many in the first steps and few in the last.

In training, the network sees rows in which a random part is covered, and learns to say what stands there, like [BERT](lm-masked-token-corruption). BERT covers 15% each time. Here the share is drawn anew for each row, from almost nothing to everything, because in use all of these occur.

A row that is partly filled at the start is no special case. Cover the dog in a photo, and the same function paints what could be there instead.

## Afterwards

<details>
<summary>How does MaskGIT fill a picture with only eight calls of the network?</summary>

In each step it guesses all open places at once and keeps only the guesses that it is most sure of. The others are guessed again, with the kept ones in view.

</details>

<details>
<summary>What goes wrong if all places are filled in a single step?</summary>

Each place is drawn by itself. Alone, each is plausible, but they do not agree with each other, and the result is a mixture of several pictures.

</details>

<details>
<summary>Why are few places filled in the first steps and many in the last?</summary>

At the start nearly nothing is known, and guesses made in the same step do not know of each other. Later the neighbors settle most places.

</details>
