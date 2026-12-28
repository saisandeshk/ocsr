<details>
<summary>For the largest `x ^ n` you walk through a trie of bits. Which child do you choose, and may you regret it?</summary>

The one with the opposite bit, if it exists. A 1 at this place is worth more than all lower places together, so no later loss can outweigh it.

</details>

<details>
<summary>Why are all numbers inserted with the same number of bits, zeros in front included?</summary>

Only then does each level of the trie mean the same place. Without the zeros, 1 and 4 would both begin with a 1 at the top.

</details>

<details>
<summary>Each question also has a limit: only numbers `n <= m` may be used. What do you do when all questions are known?</summary>

Sort the questions by their limit and the numbers too, and insert numbers as the limit grows. Each question then finds exactly the allowed ones. Sorting the questions often replaces a more complicated structure.

</details>
