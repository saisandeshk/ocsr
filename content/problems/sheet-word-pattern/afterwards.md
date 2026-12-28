<details>
<summary>Each letter stands for one word and each word for one letter. How do you check that with three sets and no loop?</summary>

There must be as many different letters as different words, and as many different pairs as either of them. A letter with two words would make one pair more. The lengths have to be compared as well.

</details>

<details>
<summary>`zip(pattern, words)` compares the pairs. Which input does it wave through?</summary>

One with different lengths: `zip` ends with the shorter one, and `"ab"` seems to fit `["dog", "cat", "fish"]`. Compare the lengths first.

</details>
