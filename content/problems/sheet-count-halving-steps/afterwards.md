<details>
<summary>A loop halves `n`, rounding down, until 1 is left. How many rounds does it make?</summary>

The largest `k` with $2^k \le n$, which is $\lfloor \log_2 n \rfloor$. In Python it is `n.bit_length() - 1`, because each halving takes away one binary digit. For a million that is 19 rounds.

</details>

<details>
<summary>A loop runs `n` times, and in each round another loop halves `n` down to 1. How does the total grow? And when the outer loop halves, and the inner one runs over what is left?</summary>

In the first case like $n \log n$: every one of the `n` rounds pays for $\log n$ halvings. In the second the inner loop runs $n + n/2 + n/4 + \dots < 2n$ times in all, so the total grows like `n`. What counts is the sum over the rounds, not the number of loops.

</details>
