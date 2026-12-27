---
name: agentic-guardrails-llm-judge-harness
title: How far can you trust the judge?
tags: [evaluation, statistics]
difficulty: Intermediate
---

## Statement

A model grades the answers of another model. It says "right" for 78 % of 5,000 answers. But the judge makes mistakes too: it lets some wrong answers pass, and fails some right ones. Before its number counts, it is compared with people on a few hundred answers. And from its mistakes there, one can compute what the 78 % really stand for.

Write

- `measure_judge(judge, human)`: two boolean arrays of the same length, "is this answer right?", once by the judge and once by people, who count as the truth. Return the pair `(sensitivity, specificity)`: which share of the truly right answers the judge calls right, and which share of the truly wrong ones it calls wrong.
- `true_share(said_right, sensitivity, specificity)`: the share of right answers that is most likely behind a share `said_right` of the judge.

For the second one, let $p$ be the true share. The judge says "right" to the right answers that it recognizes, and to the wrong ones that it misses:

$$\text{said\_right} = p \cdot \text{sensitivity} + (1 - p)(1 - \text{specificity})$$

Solve this for $p$.

### Example

Two systems, with 60 % and 80 % right answers, and a judge that recognizes 95 % of the right ones and 70 % of the wrong ones.

```python
sensitivity, specificity = 0.95, 0.70
for p in (0.6, 0.8):
    said = p * sensitivity + (1 - p) * (1 - specificity)
    print(p, round(said, 3), round(true_share(said, sensitivity, specificity), 3))
```

```text output
0.6 0.69 0.6
0.8 0.82 0.8
```

The judge sees 69 % and 82 %, so a difference of 20 points shrinks to 13.

### Rules

- In `human`, both kinds occur.
- Because of chance, the formula can give a value below 0 or above 1. Limit the result to the range from 0 to 1.
- A judge with $\text{sensitivity} + \text{specificity} \le 1$ is no better than a coin: raise a `ValueError`.
- All results are floats.

### Hints

<details>
<summary>Hint 1: the mean of a mask</summary>

`judge[human]` are the judge's words about the truly right answers. What does the mean of a boolean array say?

</details>

<details>
<summary>Hint 2: solving for p</summary>

Multiply out the right side and collect everything with $p$. The factor of $p$ is a number that also stands in the last rule.

</details>

## Theory

### A judge shrinks differences

Written differently, the equation is a straight line in $p$:

$$\text{said\_right} = (1 - \text{spec}) + p \cdot (\text{sens} + \text{spec} - 1)$$

Its slope is $\text{sens} + \text{spec} - 1$. For a perfect judge it is 1. For the judge in the example it is 0.65: a real gain of 10 points shows up as 6.5. For a judge that throws coins it is 0, and nothing of the truth comes through. So if a change of your system shows no effect, the reason may be the judge.

The same formula corrects medical tests: how many people have a disease, if the test is wrong now and then? There, it carries the names of Rogan and Gladen.

### How many labels?

The two numbers come from a sample and have errors of their own. With 100 truly wrong answers in it and a specificity of 0.70, its standard error is 0.046, and this error goes into every corrected share. For a report, one draws the labels many times with a [bootstrap](math-bootstrap-confidence-intervals) and shows an interval.

## Explanation

Agreement as a single number hides which mistakes a judge makes. "It agrees with people in 85 % of the cases" may mean that it says "right" to everything, if 85 % are right.

The formula assumes that the judge makes the same mistakes everywhere. A judge that prefers long answers is wrong more often about a system that writes long ones. So measure it on answers of *each* system that you want to compare.

Often it is better to improve the judge than to correct it: a clearer rubric, one question at a time, and the reference answer in the prompt.

## Afterwards

<details>
<summary>Which two numbers describe the mistakes of a judge?</summary>

The sensitivity, the share of right answers that it recognizes as right, and the specificity, the share of wrong ones that it recognizes as wrong.

</details>

<details>
<summary>Your system became better by 10 points, and the judge shows only 5. How can that be?</summary>

An imperfect judge shrinks differences by the factor sensitivity + specificity − 1. Here, that would be 0.5.

</details>
