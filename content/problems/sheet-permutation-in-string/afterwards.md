<details>
<summary>What does a permutation of `s1` in `s2` look like?</summary>

A window as long as `s1` in which every letter appears as often as in `s1`. The length is fixed, so each step takes in one letter and lets one go.

</details>

<details>
<summary>Every step compares 26 counts. How do you avoid that?</summary>

Keep the number of letters whose count is right, and update it for the two letters that change. Then a step costs the same for any alphabet.

</details>
