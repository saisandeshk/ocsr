<details>
<summary>The inner loop runs over the multiples of `i`: `range(i, n + 1, i)`. What is the total for all `i` up to `n`?</summary>

`n/1 + n/2 + n/3 + ...`, which is about $n \ln n$: 14 million for a million, not $n^2$. The sieve for primes has this shape.

</details>

<details>
<summary>You add up `n // i` for every `i`. How do you skip whole blocks of equal quotients?</summary>

With `q = n // i`, the last index that has the same quotient is `n // q`. The block adds `q * (j - i + 1)`, and you go on behind it.

</details>

<details>
<summary>Why does `n // i` take at most about $2\sqrt n$ different values?</summary>

There are only $\sqrt n$ indices up to the root. For every index beyond the root the quotient itself is at most $\sqrt n$. The same split at the root helps wherever two numbers have a fixed product.

</details>
