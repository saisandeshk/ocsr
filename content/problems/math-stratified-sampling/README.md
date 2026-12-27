---
name: math-stratified-sampling
title: Everybody gets a fair share
tags: [statistics, evaluation, sampling]
difficulty: Intermediate
---

## Statement

Of 1,000 patients, 20 have the disease. You put aside a fifth of them at random for testing. With bad luck, two of the sick are among them, or eight. The test then says little, and the next one says something else. A *stratified* split divides each class by itself, so that both parts have the same share of sick people as the whole.

Write `stratified_split(labels, share, seed=None)`. `labels` has the shape $(N,)$. Return a pair `(train, test)` of row numbers, both sorted upwards. From every class, the part `share` goes into the test:

$$n_\text{test} = \text{round}(\text{share} \cdot n_\text{class})$$

but at least 1 and at most $n_\text{class} - 1$, so that every class is in both parts.

### Example

Twenty of 1,000. A fifth for testing gets exactly 4 of them, for every seed.

```python
labels = np.array([1] * 20 + [0] * 980)
for seed in range(3):
    train, test = stratified_split(labels, 0.2, seed)
    print(len(train), len(test), labels[test].sum(), test[:4])
```

```text output
800 200 4 [ 0  8  9 10]
800 200 4 [ 7  8 18 19]
800 200 4 [ 0 11 12 14]
```

### Rules

- One generator, `np.random.default_rng(seed)`. Go through the classes in sorted order, and draw the test rows of a class with one call `rng.choice(rows, size=n, replace=False)`, where `rows` are the numbers of its rows, upwards.
- Every row is in exactly one of the two parts.
- A class with a single row cannot be in both parts: raise a `ValueError`.
- Labels can be numbers or words.

### Hints

<details>
<summary>Hint 1: the rows of a class</summary>

`np.flatnonzero(labels == c)` returns their numbers. How many of them go into the test?

</details>

<details>
<summary>Hint 2: what is left</summary>

A mask over all rows that starts with `False` and is set to `True` for every test row gives both parts at the end.

</details>

## Theory

### How much chance there is without it

The number of sick people in a random fifth varies with a standard deviation of about $\sqrt{20 \cdot 0.2 \cdot 0.8} = 1.8$. So between 2 and 6 is quite normal. If the model finds two thirds of the sick, the measured share can be anything from 0 to 1 when there are two of them. The stratified split takes one source of this chance away and costs nothing.

It does not take away the other one: *which* four are drawn. For that one needs [several splits](eval-corrected-resampled-t), or more data.

### When equal shares are not enough

If several rows belong to the same patient, whole patients have to go to one side, or the model recognizes them in the test. If the data have a time, the test must lie behind the training. Both are more important than equal shares, since they are about whether the test is a test at all.

## Explanation

The two limits, at least 1 and at most one less than all, matter for small classes: $\text{round}(0.2 \cdot 2)$ is 0, and the class would be missing in the test.

`round` in Python goes to the even neighbor at exactly one half: `round(2.5)` is 2. For a class of 5 and a share of 0.5 this gives 2 in the test. It hardly ever matters, but a test that compares with another program can stumble over it.

In scikit-learn: `train_test_split(X, y, test_size=0.2, stratify=y)`. Whoever forgets the argument `stratify` gets no reminder.

## Afterwards

<details>
<summary>What is a stratified split, and what is it good for?</summary>

Each class is divided by itself, so that both parts have the same shares. With rare classes, a random split can put almost none of them into the test.

</details>

<details>
<summary>When does a stratified split give a test that is too good?</summary>

When rows belong together, such as several of the same patient, or have an order in time. Then groups or times have to be separated, not single rows.

</details>
