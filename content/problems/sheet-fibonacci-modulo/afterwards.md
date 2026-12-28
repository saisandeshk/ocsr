<details>
<summary>How do you reach the Fibonacci number at $10^{15}$ in about 50 steps?</summary>

From `F(k)` and `F(k + 1)` you compute `F(2k)` and `F(2k + 1)` directly. Each step doubles the index, so the binary digits of `n` lead you there.

</details>

<details>
<summary>Why does the function return two neighboring Fibonacci numbers and not one?</summary>

The formulas for the doubled index need both. If a recursion lacks something, let it return more than was asked for.

</details>

<details>
<summary>There is a formula with the golden ratio for `F(n)`. What is wrong with it in a program?</summary>

It uses $\sqrt 5$, and floats have about 16 digits. With ordinary floats the rounded result is wrong from `n = 71` on, and a remainder modulo a prime cannot be read off it at all.

</details>
