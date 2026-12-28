---
name: db-sql-dense-rank
title: The two best prices, whoever offers them
tags: [sql, window-functions]
difficulty: Intermediate
---

## Statement

A price comparison shows for each product the lowest price and the next one above it, with *all* shops that offer it at one of these two prices. If three shops share the lowest price, the next price still has to be shown, so that one sees what is saved.

Write a query that lists these offers: `product`, `cents` and `shop`.

### Example

```text output
+---------+-------+------+
| product | cents | shop |
+---------+-------+------+
| Kettle  |  1500 | Nord |
| Kettle  |  1800 | Kubo |
| Kettle  |  1800 | Pax  |
| Lamp    |  2000 | Kubo |
| Lamp    |  2000 | Nord |
| Lamp    |  2000 | Vito |
| Lamp    |  2300 | Pax  |
+---------+-------+------+
```

### Rules

- What counts are different prices. The number of shops that offer them does not matter.
- If all shops ask the same price for a product, it has one price only.
- The rows are sorted by `product`, then by `cents`, then by `shop`.

### Hints

<details>
<summary>Hint 1: number the prices, not the offers</summary>

For the lamp, the prices are 2000, 2000, 2000, 2300 and 2500. Which numbers would you write next to them, so that "at most 2" picks the right ones?

</details>

<details>
<summary>Hint 2: without a gap</summary>

`RANK` gives 2300 the number 4, since three offers are cheaper. There is a relative that counts cheaper *prices* instead.

</details>

## Theory

### Steps of a staircase

Put the offers for a product in order of price, and equal prices stand on the same step. `DENSE_RANK` is the number of the step:

$$\text{dense rank}_i = 1 + \#\{\text{different prices below } p_i\}$$

`RANK` counts the *offers* below, and after three equal ones it goes on with 4. That is right for [medals](db-sql-rank), where the question is how many were better. Here the question is about the steps, and it does not matter how many stand on each.

## Explanation

Which of the three functions is right follows from what the reader wants to count:

- exactly two offers, whatever they cost: `ROW_NUMBER`,
- offers with fewer than two cheaper ones: `RANK`,
- the two lowest prices: `DENSE_RANK`.

As long as no two prices are equal, all three give the same result. So a test with different numbers proves nothing, and the mistake waits for the first tie.

Without window functions, one can count the steps with a subquery: `(SELECT COUNT(DISTINCT cents) FROM offers x WHERE x.product = o.product AND x.cents < o.cents) < 2`. This is the formula above, word by word. It looks at all offers of the product once for each offer, while the window sorts them once.

## Afterwards

<details>
<summary>Which numbers do RANK and DENSE_RANK give for 20, 20, 20, 23, 25?</summary>

`RANK` gives 1, 1, 1, 4, 5 and `DENSE_RANK` gives 1, 1, 1, 2, 3.

</details>

<details>
<summary>You need all rows with one of the three highest values. Which function do you use?</summary>

`DENSE_RANK`, since it counts different values and leaves no gaps.

</details>
