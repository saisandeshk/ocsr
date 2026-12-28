---
name: math-mutual-information
title: What does one column tell you about another?
tags: [math, information-theory, feature-selection]
difficulty: Intermediate
---

## Statement

A shop sells umbrellas when the weather is bad, whether it is very hot with thunderstorms or very cold with rain. On mild days it sells none. The correlation between temperature and sales is 0, since the line through the points is flat. Yet the temperature tells you nearly everything. One needs a measure that sees any kind of connection.

*Mutual information* compares the table of the joint probabilities with what it would be if both were independent:

$$I(X; Y) = KL\big(\, P(x, y) \;\big\|\; P(x)\, P(y) \,\big)$$

It counts how many bits you learn about $Y$ when somebody tells you $X$.

Write two functions. `marginal_x`, `marginal_y` and `kl_divergence` from [earlier](math-conditional-probability-bayes) [problems](math-kl-divergence) are there already.

`mutual_information(joint, base=2.0)` takes a table of probabilities, $(I, J)$, and returns $I(X; Y)$ as a `float`.

`bits_about(x, y)` takes two columns of a data table, $(N,)$ each, with labels of any kind. It builds the table from the shares of the pairs, and returns the mutual information in bits.

### Example

Nine days. The correlation of the numbers would be 0, but knowing the weather removes all doubt about the sales. The number of the day tells nothing.

```python
weather = np.array(["cold", "mild", "hot"] * 3)
sold = np.array([1, 0, 1, 1, 0, 1, 1, 0, 1])
day = np.array([1, 1, 1, 2, 2, 2, 3, 3, 3])
print(round(bits_about(weather, sold), 3), round(bits_about(day, sold), 3))
print(round(mutual_information(np.array([[0.4, 0.1], [0.1, 0.4]])), 3))
```

```text output
0.918 0.0
0.278
```

### Rules

- The result is never negative. Entries of the table may be 0.
- The labels in `x` and `y` are numbers or texts. Only which ones are equal matters.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the table of independence</summary>

From the two margins, how do you get a table in which each entry is a product? And what shape does `kl_divergence` want?

</details>

<details>
<summary>Hint 2: counting pairs</summary>

`np.unique(x, return_inverse=True)` gives each label a number from 0 on. With two such numbers for each day, which entry of the table does the day belong to?

</details>

## Theory

### Why it is what one learns

Write the divergence out, and use $P(x, y) = P(x)\, P(y \mid x)$:

$$I = \sum_{x, y} P(x, y) \log \frac{P(x, y)}{P(x) P(y)} = \sum_{x,y} P(x, y) \log \frac{P(y \mid x)}{P(y)} = H(Y) - H(Y \mid X)$$

$H(Y)$ is the [entropy](math-entropy) of $Y$ before, and $H(Y \mid X)$ the mean entropy that is left once one knows $X$. The difference is what was learned. In the example, the entropy of the sales is 0.918 bits, and nothing of it is left.

In the first line, $x$ and $y$ can be exchanged. So $X$ tells exactly as much about $Y$ as $Y$ about $X$.

### Zero means independent

A divergence is 0 only if both distributions are the same, so if $P(x, y) = P(x) P(y)$ for all pairs. A correlation of 0 says far less.

## Explanation

A [decision tree](decision-trees-information-gain) chooses its questions with this number, there called information gain: which column, asked now, leaves the least doubt about the answer?

The danger is in columns with many different values. If each of the nine days has a number of its own, this number "tells" everything about the sales, and nothing about tomorrow. With few data, even pure noise has a positive mutual information. The surplus is about $\frac{(I - 1)(J - 1)}{2 N \ln 2}$ bits for $N$ rows. Multiplied by $2N \ln 2$, the mutual information is close to [chi-square](math-joint-distributions-independence).

It also looks at each column alone. Take $y$ as "exactly one of $a$ and $b$ is on". Then $a$ tells 0 bits, $b$ tells 0 bits, and both together tell everything.

For numbers such as a temperature, one first has to form groups, and the result depends on how one does it.

## Afterwards

<details>
<summary>What does the mutual information of $X$ and $Y$ say?</summary>

How many bits one learns on average about one of them when the other is told.

</details>

<details>
<summary>The correlation of two columns is 0, and their mutual information is not. What do you conclude?</summary>

They are connected, but not along a line.

</details>

<details>
<summary>A column holds a different number in each row. Why is its high mutual information with the answer worthless?</summary>

It only gives the rows names. For a new row, the name is new, and says nothing.

</details>
