---
name: python-if-elif-else
title: The raise that leaves you with less (brackets)
tags: [python, basics, conditions]
difficulty: Beginner
---

## Statement

Income up to 10,000 is free of tax. What lies above that costs 20 %, and what lies above 40,000 costs 40 %. Many people read this as "whoever earns 40,001 pays 40 %", and are afraid of a raise. Under such a rule, they would be right. Discounts, shipping costs and grades are often written in this second way, and then one step over a border changes everything at once.

A table of brackets is a list of pairs `(above, rate)`, such as `[(0, 0.0), (10_000, 0.2), (40_000, 0.4)]`. Write three functions.

- `rate_at(income, brackets)` returns the rate of the highest bracket that the income has reached, that is, for which `income > above`.
- `cliff_tax(income, brackets)` takes this rate for the *whole* income.
- `tax(income, brackets)` takes each rate only for the part of the income that lies in its bracket.

### Example

One euro more, under both rules. Then the income at which one has again what 40,000 left under the first rule.

```python
brackets = [(0, 0.0), (10_000, 0.2), (40_000, 0.4)]
for income in (40_000, 40_001):
    left = [income - rule(income, brackets) for rule in (cliff_tax, tax)]
    print(income, [round(x, 2) for x in left])
again = 40_001
while again - cliff_tax(again, brackets) < 32_000:
    again += 1
print(again)
```

```text output
40000 [32000.0, 34000.0]
40001 [24000.6, 34000.6]
53334
```

### Rules

- An income that is exactly at a border has not reached the bracket above it.
- The brackets are in ascending order, and the first one begins at 0. An income of 0 has the rate of the first one.
- `income` is never below 0. There may be any number of brackets, also a single one.

### Hints

<details>
<summary>Hint 1: which condition comes first?</summary>

An income of 50,000 is above 0, above 10,000 and above 40,000. If you ask in this order and stop at the first yes, you get the lowest rate. From which end do you have to ask?

</details>

<details>
<summary>Hint 2: how much lies in a bracket?</summary>

A bracket goes from its own border to the border of the next one, and the last has no end. The part of the income in it ends at the income or at the next border, whichever is lower. For an income below the bracket, this part must not become negative.

</details>

## Theory

### Two rules, two pictures

Under the second rule, the tax is a line with bends. At each border it becomes steeper, but it never jumps. So one euro more costs at most 40 cents, and always leaves something.

Under the first rule, the line jumps at each border. At 40,000 the rate goes from 20 % to 40 %, for everything that was earned before as well: 8,000 more, for one euro. A rule with a jump like this is called a *cliff*, and people behave accordingly: they stop right before it.

The rate that holds for the next euro is called the *marginal* rate. The tax divided by the whole income is the *average* rate. Under the second rule, the average rate is always the lower one. With 50,000, it is 10,000 / 50,000 = 20 %, while the marginal rate is 40 %.

## Explanation

Conditions that overlap depend on their order. In a chain of `if` and `elif`, only the first one that holds is used, so the narrowest has to come first. When the chain is written into the program, it breaks the day somebody adds a line in the wrong place. A table that the program walks through has the order in the data, and new brackets need no new code.

The other place for mistakes is the border itself. "Above 40,000" and "from 40,000 on" differ for one single income, and it is always this one that somebody asks about. So decide it, write it down, and test the border and one step to each side of it.

## Afterwards

<details>
<summary>In a chain of <code>if</code> and <code>elif</code>, several conditions hold. What happens?</summary>

Only the first one is used. So a condition that is part of another one has to stand before it, or it is never reached.

</details>

<details>
<summary>What is the difference between a marginal rate and an average rate?</summary>

The marginal rate holds for the next euro, the average rate is the tax divided by the whole income. If each rate counts only inside its bracket, going into a higher bracket never leaves you with less.

</details>

<details>
<summary>Which values do you test in a function with a border at 100?</summary>

The border itself and one step to each side: 99, 100 and 101. A `>` in the place of a `>=` is wrong for one value only.

</details>
