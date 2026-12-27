<details>
<summary>When does `a` have an inverse modulo `m`?</summary>

When 1 is their only common divisor. Then the extended Euclidean algorithm gives `a * x + m * y == 1`, and modulo `m` the `x` is the inverse.

</details>

<details>
<summary>Which other way is there when `m` is prime, and what do you need it for?</summary>

$a^{m-2} \bmod m$, by Fermat's little theorem. It is how you divide in a count modulo $10^9 + 7$, for example in binomial coefficients. In Python `pow(a, -1, m)` works for any `m`.

</details>
