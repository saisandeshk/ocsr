<details>
<summary>Your computer becomes a thousand times faster. How much larger can the input be when the cost is `n`, `n^2` or `2^n`?</summary>

A thousand times larger, about 32 times larger, and only about 10 more. What was hopeless with $2^n$ stays hopeless.

</details>

<details>
<summary>A search for the last `n` that still fits sets `lo = mid` when `mid` fits. Why must the middle be rounded up?</summary>

With two candidates left, a middle that is rounded down is `lo` itself, and `lo = mid` changes nothing: the loop never ends. The rule: `lo = mid` needs `(lo + hi + 1) // 2`.

</details>

<details>
<summary>Why does the search for the largest `n` not try the cost `2 ** n` in the same way as the others?</summary>

The first middle is near half the budget, and for a budget of $10^{18}$ no memory can hold `2 ** n` then. A search needs a test that can be carried out everywhere between its ends. Here `budget.bit_length() - 1` is the answer at once.

</details>
