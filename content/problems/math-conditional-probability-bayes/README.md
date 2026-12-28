---
name: math-conditional-probability-bayes
title: Which machine made the faulty part?
tags: [math, probability, bayes]
difficulty: Beginner
---

## Statement

Three machines make the same part. You know how much each one makes, and how often each one fails. Now a faulty part lies on the table. Which machine did it come from? What you know is "faulty, if from machine 3". What you want is "from machine 3, if faulty". The two are not the same number.

Between them stands one table, the *joint distribution*. Entry $[i, j]$ is the probability that $X = i$ and $Y = j$ happen together. From it, one reads everything else. Write four functions.

`joint_table(p_x, y_given_x)` builds it. `p_x` is $(I,)$, and row $i$ of `y_given_x`, $(I, J)$, holds the probabilities of $Y$ if $X = i$. Return $(I, J)$.

$$P(X = i, Y = j) = P(X = i)\; P(Y = j \mid X = i)$$

`marginal_x(joint)` returns the probabilities of $X$ alone, $(I,)$, and `marginal_y(joint)` those of $Y$ alone, $(J,)$.

`conditional_x_given_y(joint, y_index)` returns the probabilities of $X$ if one knows that $Y$ is `y_index`, $(I,)$.

### Example

Machine 3 makes only a fifth of all parts. But 10% of its parts are faulty. So 59% of the faulty parts are its work.

```python
made = np.array([0.5, 0.3, 0.2])
good_or_faulty = np.array([[0.99, 0.01], [0.97, 0.03], [0.90, 0.10]])
joint = joint_table(made, good_or_faulty)
print(joint.round(3))
print(marginal_y(joint).round(3))
print(conditional_x_given_y(joint, 1).round(3))
```

```text output
[[0.495 0.005]
 [0.291 0.009]
 [0.18  0.02 ]]
[0.966 0.034]
[0.147 0.265 0.588]
```

### Rules

- $X$ runs along the rows and $Y$ along the columns.
- The column `y_index` holds at least one probability above 0.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the table</summary>

Each row of `y_given_x` has to be multiplied with its own number. What happens if you write `p_x * y_given_x`, and what shape would `p_x` need?

</details>

<details>
<summary>Hint 2: knowing that it is faulty</summary>

Only one column of the table is still possible. Its numbers have the right proportions to each other. What is missing?

</details>

## Theory

### Bayes' theorem is reading the table twice

One entry of the table can be written in two ways, by row or by column:

$$P(X{=}i)\, P(Y{=}j \mid X{=}i) \;=\; P(X{=}i, Y{=}j) \;=\; P(Y{=}j)\, P(X{=}i \mid Y{=}j)$$

Divide by $P(Y = j)$, and the condition is turned around:

$$P(X{=}i \mid Y{=}j) = \frac{P(X{=}i)\, P(Y{=}j \mid X{=}i)}{\sum_k P(X{=}k)\, P(Y{=}j \mid X{=}k)}$$

The sum below is the sum of the column. This is Bayes' theorem. It needs no separate function here: it is the column of the table, divided by its sum.

### With 1000 parts

Machine 1 makes 500 parts, 5 of them faulty. Machine 2 makes 300, 9 faulty. Machine 3 makes 200, 20 faulty. There are 34 faulty parts, and 20 of them are from machine 3. Whoever counts in this way does not mix up the two conditions.

## Explanation

The rows of `y_given_x` add up to 1, and its columns need not. In the joint table, all entries together add up to 1. In the answer of the last function, it is the numbers for the different machines that add up to 1 again.

Three common mistakes: to divide by the sum of the row, which leads back to where one started. To return the column without dividing. And to say "machine 3 fails most often, so it was machine 3" without looking at how much it makes. With 2% of the production instead of 20%, it would no longer be the most likely one.

A classifier such as naive Bayes does the same. $X$ is the class, $Y$ is what one sees, and the shares of the classes are part of the answer. If they change between training and use, the answers are off, even if the model of each class is right.

## Afterwards

<details>
<summary>What does an entry of a joint distribution say, and what do its rows add up to?</summary>

How likely the two values are together. A row adds up to the probability of its $X$, a column to that of its $Y$.

</details>

<details>
<summary>How do you get $P(X \mid Y = j)$ from the joint table?</summary>

Take column $j$ and divide it by its sum.

</details>

<details>
<summary>You know $P(\text{faulty} \mid \text{machine})$. What else do you need for $P(\text{machine} \mid \text{faulty})$?</summary>

How much each machine makes.

</details>
