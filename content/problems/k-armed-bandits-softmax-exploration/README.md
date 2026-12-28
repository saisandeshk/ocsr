---
name: k-armed-bandits-softmax-exploration
title: The better it looks, the more often it is tried (softmax exploration)
tags: [bandits, exploration]
difficulty: Beginner
---

## Statement

Three headlines compete for one place. Two of them do well, the third is a disaster. [ε-greedy](k-armed-bandits-epsilon-greedy-action) explores without a look at that: a random pick hits the disaster as often as the runner-up. *Softmax exploration*, also called Boltzmann exploration, tries each arm the more often, the better it looks so far:

$$p_i = \frac{e^{q_i / T}}{\sum_j e^{q_j / T}}$$

where $q_i$ is the mean reward of arm $i$ so far. The temperature $T$ says how much a difference counts. If it is high, all arms are nearly equal. If it is low, the best one gets almost everything.

- `softmax_probabilities(q_values, temperature)` returns the $K$ probabilities, shape $(K,)$, for `q_values` of the same shape.
- `temperature_for(q_values, share)` answers the question that comes next: which temperature? It returns the one at which the best arm has the probability `share`, as a `float`.

There is no formula for the second one. But the share of the best arm only falls when the temperature rises, so one can search for it.

### Example

What each headline earns, first in dollars and then in cents. The same temperature explores in one case and is almost blind to the other arms in the second.

```python
dollars = np.array([0.50, 0.40, 0.10])
for pays in (dollars, 100 * dollars):
    print(softmax_probabilities(pays, 0.1).round(3))
for pays in (dollars, 100 * dollars):
    t = temperature_for(pays, share=0.7)
    p = softmax_probabilities(pays, t)
    print(round(t, 3), p.round(3), "loses", round(pays.max() - p @ pays, 3))
```

```text output
[0.721 0.265 0.013]
[1. 0. 0.]
0.11 [0.7   0.282 0.018] loses 0.036
10.984 [0.7   0.282 0.018] loses 3.55
```

The last number is what a round costs on average, compared with always taking the best one. With ε-greedy and the same 70 % for the best arm, the others get 15 % each, and a round costs 0.075 dollars: twice as much.

### Rules

- The temperature is above 0. It can be so low that $q_i / T$ is a million. There is no overflow and no `nan` then.
- For `temperature_for`, one arm is strictly the best, and $1/K <$ `share` $< 1$. The temperature that is returned gives the best arm its share to within $10^{-6}$.
- `q_values` is not changed.

### Hints

<details>
<summary>Hint 1: large numbers in the exponent</summary>

$e^{1000}$ is too large for a float. What happens to the probabilities if you take the same number away from every $q_i$? Which number would leave no exponent above 0?

</details>

<details>
<summary>Hint 2: a search between two temperatures</summary>

You need a temperature that is too low and one that is too high. The first can be 0, if you never use it. The second can be doubled until it is high enough. Then look at the middle, and throw away one of the halves.

</details>

<details>
<summary>Hint 3: which half</summary>

If the best arm has *more* than its share in the middle, is this temperature too low or too high?

</details>

## Theory

### The temperature has a unit

The formula divides a reward by $T$, so $T$ is measured in the same unit as the rewards. If you count in cents and not in dollars, all $q_i$ are 100 times as large, and only 100 times the temperature gives the same behavior. Look at the example: 0.110 and 10.984.

That is why a temperature that worked for one task says nothing about the next. The *share* has no unit. "The best one gets 70 %" means the same everywhere.

Two arms alone make it clear. Their probabilities have the ratio

$$\frac{p_1}{p_2} = e^{(q_1 - q_2)/T}$$

At a difference of $T$, the better one is taken $e \approx 2.7$ times as often, at $5T$ about 150 times.

## Explanation

Taking away the largest value changes nothing: the factor $e^{-\max q / T}$ stands above and below the line. But now the largest exponent is 0, and the others are negative. They can become so small that $e^x$ is 0, and that is the right answer to many digits.

The search halves the interval in each round. A hundred rounds are more than any float has digits, and cost nothing here.

What softmax exploration does not know is how *often* an arm was tried. An arm that was pulled once and was unlucky gets a small probability, as if its value were certain. [UCB](rl-ucb-action-selection) and [Thompson sampling](rl-bandit-testbed) take that into account. With a temperature that stays the same, softmax also goes on losing the same amount in every round, forever. In practice, one lets it sink.

The same formula with the same name for $T$ draws [the next word of a language model](problem-192-temperature-sampling).

## Afterwards

<details>
<summary>What does softmax exploration do better than ε-greedy?</summary>

It does not waste its tries on arms that are known to be terrible. A random pick of ε-greedy takes each arm equally often. Softmax takes the runner-up often and the worst one hardly ever.

</details>

<details>
<summary>All rewards are now given in cents and no longer in dollars. What happens to a player with softmax exploration?</summary>

With the old temperature, all differences count 100 times as much, and it takes the best arm nearly always. The temperature has the unit of the reward and has to grow by the same factor.

</details>
