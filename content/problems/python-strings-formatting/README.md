---
name: python-strings-formatting
title: Why does 2.675 become 2.67? (money and formats)
tags: [python, strings, numbers]
difficulty: Intermediate
---

## Statement

`round(2.675, 2)` returns 2.67, and `int(19.99 * 100)` returns 1998. Neither is an error of Python's. A `float` is a fraction with a power of two below the line, and 2.675 is not one of them. What is stored lies a tiny bit lower, and rounding is honest about it. For a temperature nobody cares. In a bill, the cent is missing, and the columns do not add up.

So count money in whole cents, and write the point only when you show it. Write three functions.

- `cents(price)` turns a text such as `"19.99"`, `"7"` or `"0.5"` into whole cents, an `int`.
- `with_tax(amount, percent)` adds a tax of `percent` percent to an amount in cents, both whole numbers, and rounds to whole cents. Half a cent is rounded up.
- `receipt(items)` takes a list of tuples `(name, count, price)`, with the price as a text, and returns the lines of a receipt as one text.

Each line of the receipt has three columns side by side: the name on the left of 12 places, the count on the right of 4 places, and `count` times the price on the right of 10 places. The amount has two digits after the point and a comma between the thousands. After the items follows a line with the name `total`, no count, and the sum.

### Example

```python
print(round(2.675, 2), int(19.99 * 100), 0.1 + 0.2)
print(cents("19.99"), cents("7"), cents("0.5"), with_tax(250, 19))
print(receipt([("tea", 3, "2.35"), ("lamp", 1, "19.99"), ("chair", 12, "104.5")]))
```

```text output
2.67 1998 0.30000000000000004
1999 700 50 298
tea            3      7.05
lamp           1     19.99
chair         12  1,254.00
total             1,281.04
```

### Rules

- A price has at most two digits after the point and is not negative.
- A name longer than 12 letters is cut after 12 of them, so that the columns stay in line.
- The lines are joined with `"\n"`, and there is no line break at the end. Without items, only the line with the total is left.

### Hints

<details>
<summary>Hint 1: from the text to cents</summary>

Do not go through a `float`. Cut the text at the point. What stands behind it has two digits, one, or none, and must have two before you read it as a number. On which side do you fill up?

</details>

<details>
<summary>Hint 2: rounding without fractions</summary>

`//` rounds down. If you add half of the divisor first, it rounds to the nearest whole number, and exactly half goes up.

</details>

<details>
<summary>Hint 3: the columns</summary>

In an f-string, a colon begins the format: `<12` is left of 12 places, `>10` right of 10, `,` puts a comma between thousands, and `02d` is a whole number with at least two digits. Write the euros and the cents of an amount as two numbers.

</details>

## Theory

### What is stored

Ask Python for all digits:

```text
Decimal(2.675)  =  2.67499999999999982236431605997495353221893310546875
Decimal(0.125)  =  0.125
```

The first lies below the middle between 2.67 and 2.68, so 2.67 is the nearer one. The second is exact, because $0.125 = 1/8$. Here `round(0.125, 2)` really has to decide a tie, and it takes the *even* neighbor: 0.12. In the same way, `round(0.5)` is 0 and `round(2.5)` is 2. If one always rounds up, long columns of numbers become a little too large on the whole. With the even neighbor, half of the ties go each way. Most rules for money ask for "half up" nevertheless, so one has to say it.

$19.99 \cdot 100$ gives 1998.9999999999998, and `int` cuts off all that follows the point. `round` would have saved this one. It is still safer not to depend on it.

## Explanation

A price of `"0.5"` is 50 cents and not 5. This is the mistake that comes from cutting at the point and reading both sides as numbers. Filling up on the right with `ljust(2, "0")` avoids it. The same mistake the other way round is to show 5 cents as `0.5`, and the format `02d` avoids that.

Whole numbers in Python have no largest value, so sums of cents are always exact. Where a price can have more digits, such as for electricity or in currencies with three digits, `decimal.Decimal` counts in tens and takes the way of rounding as an argument: `quantize(Decimal("0.01"), ROUND_HALF_UP)`. Make it from a text. `Decimal(2.675)` begins with the damage already done.

Databases have the type `NUMERIC(10, 2)` for money, and most payment services take and return whole cents.

## Afterwards

<details>
<summary>Why does <code>round(2.675, 2)</code> give 2.67?</summary>

2.675 cannot be stored exactly as a `float`. The stored number lies a little below, and so 2.67 is nearer than 2.68.

</details>

<details>
<summary>How do you store amounts of money?</summary>

As whole numbers of the smallest unit, such as cents, or as `Decimal` made from texts. The point is put in when the amount is shown.

</details>

<details>
<summary>What do <code>round(0.5)</code>, <code>round(1.5)</code> and <code>round(2.5)</code> return?</summary>

0, 2 and 2. If a number lies exactly in the middle, Python takes the even neighbor.

</details>
