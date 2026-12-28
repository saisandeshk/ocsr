<details>
<summary>You add up the numbers of divisors of 1 to `n`. How does it turn into a sum without any divisor search?</summary>

Ask each `j` how many numbers up to `n` it divides: `n // j`. Instead of the divisors of every number you count the multiples of every divisor.

</details>

<details>
<summary>The sum of `n // j` is taken only up to the root, doubled, and `r * r` is taken away. Why?</summary>

You count pairs with `i * j <= n`. In each pair one of the two is at most the root. Doubling covers both cases, and the pairs in which both are at most the root were counted twice.

</details>
