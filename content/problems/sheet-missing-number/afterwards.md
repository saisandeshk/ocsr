<details>
<summary>Name two ways to find the missing number with constant extra memory. What does the second one avoid?</summary>

The sum: $n(n+1)/2$ less the sum of the list. And XOR over `0..n` and all values, where each number that is present cancels itself. XOR cannot overflow, which matters in C and not in Python.

</details>

<details>
<summary>Two numbers are missing. What do you add?</summary>

A second equation. The sums give $a + b$, the sums of the squares give $a^2 + b^2$, and the two determine the pair. With XOR you get `a ^ b` and split all numbers by one bit in which `a` and `b` differ.

</details>
