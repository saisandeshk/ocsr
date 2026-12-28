<details>
<summary>One number `r` appears twice and one, `m`, is missing. What do the sum and the sum of the squares tell you?</summary>

Compared with what `1..n` would give, the first is off by $r - m$ and the second by $r^2 - m^2$. Their quotient is $r + m$, and sum and difference give both.

</details>

<details>
<summary>Two unknown numbers need two facts. Which second fact do you get with XOR instead of squares?</summary>

XOR over the list and `1..n` leaves `r ^ m`. A bit that is 1 in it separates the two: split all numbers by that bit, and each half leaves one of them. One look at the list says which one is there twice.

</details>
