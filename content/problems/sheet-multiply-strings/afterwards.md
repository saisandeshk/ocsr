<details>
<summary>You multiply two numbers by hand, digit by digit. At which place of the result does the product of two digits count?</summary>

Counted from the right and from 0, at the sum of their two places. All products with the same sum are added in one cell, and the carries are settled once at the end.

</details>

<details>
<summary>How many digits can the product of an `m`-digit and an `n`-digit number have?</summary>

`m + n` or one less: 99 · 99 is 9801, and 10 · 10 is 100. So a list of `m + n` cells is always enough, and at most one zero has to be taken off the front, unless a factor is 0.

</details>

<details>
<summary>This solution leaves the product to Python. What do you have to know about `int` and `str` for very long numbers?</summary>

Python refuses to convert more than 4300 digits until you raise the limit, because the conversion takes about $n^2$ steps. Multiplying is quicker than that: $n^{1.58}$.

</details>
