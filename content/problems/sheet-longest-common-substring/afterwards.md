<details>
<summary>You look for the longest piece that two strings share. How does binary search help?</summary>

A shared piece of length 5 contains one of length 4, so the lengths read yes, yes, no, no. For one length, compare the pieces of both strings by a rolling hash.

</details>

<details>
<summary>You read `b` and keep the longest match that ends here. The next letter does not fit. How much of the match do you throw away?</summary>

Only as much of its front as needed until a shorter end of it can go on. The suffix automaton in the solution knows these shorter ends, and the prefix function does the same for a single pattern.

</details>
