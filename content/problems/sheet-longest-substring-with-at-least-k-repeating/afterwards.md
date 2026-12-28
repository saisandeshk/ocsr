<details>
<summary>Every letter of the piece must appear at least `k` times. What does a letter that is rarer in the whole string tell you?</summary>

No good piece can contain it, so it cuts the string into parts that can be solved one by one. If no letter is rare, the whole string is the answer.

</details>

<details>
<summary>Why does an ordinary sliding window fail for "at least `k` times each", and how do you repair it?</summary>

A longer window can be bad and good again, so no end knows when to move. Fix the number of different letters, from 1 to 26, and slide once for each. Then the left end has a rule.

</details>

<details>
<summary>How deep can the recursion become, and why?</summary>

About 26 levels at most: each one removes at least one letter from the alphabet of its parts. That bound comes from the letters and not from the length.

</details>
