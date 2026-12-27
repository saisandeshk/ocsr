<details>
<summary>How does a list of numbers from 1 to `n` become a linked list?</summary>

Read `nums[i]` as an arrow from `i` to the next place. Two places with the same value point to the same one, so the path runs into a cycle, and the repeated value is where the cycle begins.

</details>

<details>
<summary>Why does the walk start at index 0?</summary>

No value is 0, so nothing points there. The start lies outside the cycle, and the way in leads through the repeated value.

</details>

<details>
<summary>What would you do if the list could be changed, or memory did not matter?</summary>

Sort it and compare neighbors, or keep a set of what you have seen. The two rules of the task exclude both.

</details>
