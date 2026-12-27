<details>
<summary>"Group what is the same in some sense." What do you have to find?</summary>

A key that is equal for exactly those that belong together: here the sorted letters, or the count of each letter. Then one pass with a dictionary of lists does the grouping.

</details>

<details>
<summary>Why is the count of the letters turned into a tuple before it becomes a key?</summary>

A key has to be hashable, and a list can change, so it is not. The count takes `n` steps for a word of `n` letters, sorting takes $n \log n$; for short words that is no difference to speak of.

</details>
