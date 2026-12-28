<details>
<summary>Only some places of a list should change, and all others stay. Which pattern does this solution show?</summary>

Take out the values that belong to these places, change that short list, and hand its values back one by one while you walk again. Sorting only the vowels needs the same three steps.

</details>

<details>
<summary>How do two pointers do it in one pass, and what does Python need for that?</summary>

Each pointer moves inward to its next vowel, the two are swapped, and both move on. A string cannot be changed in Python, so you work on `list(s)` and join it at the end.

</details>
