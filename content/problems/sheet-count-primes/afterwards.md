<details>
<summary>Why does the crossing out begin at `i * i`, and why does the outer loop end at the root of `n`?</summary>

Smaller multiples of `i` have a smaller factor and are crossed out already. And every number below `n` that is not prime has a factor of at most $\sqrt{n}$.

</details>

<details>
<summary>What does the sieve cost?</summary>

About $n \log \log n$ steps, which is hardly more than `n`, and one byte for each number. Trial division needs up to $\sqrt{n}$ steps for every single number.

</details>
