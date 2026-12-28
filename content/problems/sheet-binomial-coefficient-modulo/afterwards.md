<details>
<summary>You compute a fraction modulo a prime. Why can you not divide the two remainders?</summary>

The remainders no longer divide each other as the true numbers do. Dividing means multiplying by the inverse, `pow(den, mod - 2, mod)`.

</details>

<details>
<summary>Why is `k` replaced by `min(k, n - k)`?</summary>

Choosing `k` things is the same as choosing the `n - k` that stay. For `k` close to `n` that turns a long product into a short one.

</details>

<details>
<summary>Very many binomial coefficients are asked, all with `n` up to a million. What do you prepare?</summary>

All factorials modulo the prime and their inverses. Then each answer is two multiplications. The inverses take one power, and from there you go down step by step.

</details>
