<details>
<summary>Three nested loops each begin where the one around them stands: `i <= j <= k`. What do they count?</summary>

The ways to choose three of `n` things when the order does not matter and a thing may be taken again: $n(n+1)(n+2)/6$.

</details>

<details>
<summary>And when each loop begins one further, so that `i < j < k`? What does that save for a brute force over all triples?</summary>

$n(n-1)(n-2)/6$, the triples of different things. That is about a sixth of $n^3$, so it still grows by a factor of 8 when `n` doubles.

</details>

<details>
<summary>How do you check a formula for three nested loops that you have worked out by hand?</summary>

Run the loops for `n = 0, 1, 2, 3` and compare. The count is a polynomial of degree 3, and two of these that agree at four places are the same.

</details>
