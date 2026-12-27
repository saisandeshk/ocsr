<details>
<summary>What does `n & (n - 1)` do to `n`, and why?</summary>

It clears the lowest 1. Subtracting 1 turns that bit into 0 and the zeros below it into ones, and leaves everything above as it is.

</details>

<details>
<summary>How many rounds does the loop need with it?</summary>

As many as there are ones. For $2^{30}$ that is one, where a loop over all bits needs 31.

</details>
