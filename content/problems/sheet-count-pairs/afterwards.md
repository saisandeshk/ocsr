<details>
<summary>The inner loop begins at `i + 1`. What do the two loops count, and which formula follows?</summary>

Every pair of two different positions once, whatever their order: $n(n-1)/2$. If the inner loop begins at `i`, the `n` pairs of a position with itself come in, and it is $n(n+1)/2$.

</details>

<details>
<summary>Why does the formula for the number of pairs use `//` and not `/`?</summary>

`/` gives a float with about 16 correct digits. For `n = 10**12` it is off by more than 30 million. `//` is exact, because one of `n` and `n - 1` is even.

</details>
