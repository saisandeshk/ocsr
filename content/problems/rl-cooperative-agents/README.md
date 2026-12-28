---
name: rl-cooperative-agents
title: The team has won. Thanks to whom? (reward for many agents)
tags: [reinforcement-learning, multi-agent]
difficulty: Advanced
---

## Statement

Sixty people like the same bar. If four of them are there, the evening is perfect, and with thirty nobody has fun. There are six evenings a week, and everybody chooses one, without talking to the others. How do they learn to share the evenings well?

If $x_k$ people come on the evening $k$, that evening is worth $f(x_k) = x_k\, e^{-x_k / c}$ for all of them together, with $c = 4$. The result of the week is the sum over the evenings, and all want it to be large.

What should each one be rewarded with? The result of the *whole* week is the right goal, but nobody can see their own part in it: if it gets better, somebody else may have been the reason. One's *own* evening is clear, and it makes selfish: everybody goes where the most fun is, until it is gone. The best is the *difference* that one makes: the result of the week, minus what it would have been without oneself.

Write two functions. `choices` holds the evening of each person, whole numbers from 0 to `evenings - 1`, $(N,)$.

- `team_reward(choices, evenings, c)` returns $\sum_k f(x_k)$.
- `difference_rewards(choices, evenings, c)` returns, for each person, how much smaller the sum would be if they had stayed at home, $(N,)$. It is negative for those who spoil more than they bring.

### Example

`learn` is given: 60 agents try out evenings and remember what each one has brought them. They get the reward that a function calculates from all choices.

```python
def team(choices):
    return np.full(len(choices), team_reward(choices, 6, 4.0))

def own(choices):
    return np.exp(-np.bincount(choices, minlength=6) / 4.0)[choices]

def difference(choices):
    return difference_rewards(choices, 6, 4.0)

print(difference_rewards(np.array([0, 0, 0, 0, 0, 0, 1]), 6, 4.0).round(3))
for reward in (team, own, difference):
    choices = learn(reward, rounds=400, seed=0)
    print(f"{reward.__name__:10} week: {team_reward(choices, 6, 4.0):.2f},"
          f" people: {np.bincount(choices, minlength=6)}")
```

```text output
[-0.094 -0.094 -0.094 -0.094 -0.094 -0.094  0.779]
team       week: 5.32, people: [13 17  6  9  9  6]
own        week: 4.95, people: [11 10 10  9 11  9]
difference week: 7.36, people: [ 4 40  4  4  4  4]
```

### Rules

- Evenings on which nobody comes count 0.
- Without a loop over the people. With 100,000 of them, less than a tenth of a second.

### Hints

<details>
<summary>Hint 1: count first</summary>

`np.bincount(choices, minlength=evenings)` has all that the result depends on.

</details>

<details>
<summary>Hint 2: who stays at home changes one evening only</summary>

All other evenings cancel in the difference. What is left is $f(x_k) - f(x_k - 1)$ for the evening of this person, and it is the same for all who were there.

</details>

## Theory

### Same direction, less noise

The difference reward is $D_i = G(\text{all}) - G(\text{all but } i)$. The second term does not depend on what $i$ does. So whatever raises $D_i$ raises $G$ by the same amount: who is selfish with this reward helps the team.

At the same time, it leaves out what the others do. The result of the week varies with 59 other people, and one's own part disappears in it. The more agents there are, the harder it is to learn from the result of the team. The difference stays equally clear.

One's own evening is clear as well, but it points in the wrong direction. Whoever goes to a full bar has a little fun and takes some from everybody else, and only the first is in their reward.

## Explanation

Look at the numbers of people. With the difference, five evenings have exactly four guests, and forty people share the sixth. That is no mistake: with sixty people for six evenings of four, the best is to give one evening up. Nobody was told to. Each of the forty would make another evening worse than they make this one.

The same question comes up wherever many work on one goal. Who gets the bonus in a team? Which of the experts of a [mixture](txf-llmeng-mixture-of-experts) was useful? Which feature has helped a model? There, the [value of Shapley](research-shap-exact-shapley) goes one step further and takes the mean over all orders in which the others could have come.

To know what would have happened without somebody, one needs a formula for the result, or a model that has learned it. In large systems, a network estimates it, and agents that are trained together can act alone later.

## Afterwards

<details>
<summary>Many agents work for one goal. Why is the result of the team a bad reward for each of them?</summary>

It depends on what all others do as well. With many agents, the part of one of them disappears in the noise of the rest.

</details>

<details>
<summary>What is a difference reward?</summary>

The result of the team, minus the result that it would have had without this agent. It says what the agent itself has brought, and it rises exactly if the result of the team does.

</details>
