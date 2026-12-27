<details>
<summary>How does the loop get $x^{13}$, and which digits decide?</summary>

13 is 1101 in binary, so $x^{13} = x^8 \cdot x^4 \cdot x$. The base is squared once per digit, and the result takes it where the digit is 1. An exponent of $10^{18}$ needs 60 rounds.

</details>

<details>
<summary>Where do you take the remainder, and why may you?</summary>

After every multiplication, because the remainder of a product depends only on the remainders of its factors. Taken only at the end, the number would have more digits than fit into memory.

</details>

<details>
<summary>What else can you raise to a power like this?</summary>

Anything whose product may be grouped as you like. With matrices the same loop gives the `n`-th Fibonacci number in $\log n$ steps.

</details>
