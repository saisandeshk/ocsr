<details>
<summary>A question about the minimum of a range takes two stored ranges that overlap. Why is that allowed, and for sums not?</summary>

Counting a value twice does not change a minimum. It does change a sum. The same shortcut works for the maximum, the greatest common divisor, AND and OR.

</details>

<details>
<summary>What does `table[k][i]` hold, and how does it come from the row before?</summary>

The minimum of the $2^k$ values from `i` on: the smaller one of two ranges half as long, at `i` and at `i + 2 ** (k - 1)`.

</details>

<details>
<summary>One value changes. What happens to the table, and what do you take instead?</summary>

Up to about `n` entries contain it and are wrong now. A segment tree renews only $\log n$ nodes, and pays for it with about $\log n$ steps per question.

</details>
