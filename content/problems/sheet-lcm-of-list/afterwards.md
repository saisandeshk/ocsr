<details>
<summary>How do you get the least common multiple of two numbers, and in which order do you compute it where numbers have a fixed size?</summary>

`a // gcd(a, b) * b`. Divide first: `a * b` may be too large although the result fits.

</details>

<details>
<summary>The result should be given modulo 7. Why may you not take the remainder after each step?</summary>

The next step needs the common divisors of the true number, and the remainder has others. For 4, 6, 10 that gives 3, and 60 leaves 4. Collect the highest power of each prime instead and multiply those.

</details>

<details>
<summary>Why does the loop begin with 1, and with what would it begin for the greatest common divisor?</summary>

Each start changes nothing: `lcm(1, x)` is `x`, and `gcd(0, x)` is `x`. That also settles what an empty list gives.

</details>
