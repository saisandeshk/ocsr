<details>
<summary>How do you count the numbers up to `n` that have no common factor with it, without looking at each?</summary>

For every prime `p` that divides `n`, one in `p` numbers falls away: $n \cdot (1 - 1/p) \cdots$. Each prime counts once, whatever its exponent.

</details>

<details>
<summary>Why does the solution write `result -= result // p` and not multiply by `1 - 1 / p`?</summary>

`1 / p` is a float and is rounded. The division is exact here, because `result` still contains the factor `p`.

</details>

<details>
<summary>What do you need this number for?</summary>

Powers repeat: if `a` and `n` have no common factor, $a^{\varphi(n)}$ leaves 1 modulo `n`. That lets you shorten gigantic exponents, and it is how an RSA key is made.

</details>
