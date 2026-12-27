<details>
<summary>The counter of the vote is back at 0. What does that mean for the part of the list behind you?</summary>

Every vote for the candidate was canceled by another value. This part can be forgotten: a value with more than half of the whole list also has more than half of the rest.

</details>

<details>
<summary>Why is there a second pass?</summary>

The loop ends with a candidate even when there is no majority: `[1, 2, 3]` gives 3. Counting it once tells. When the task promises a majority, the second pass can go.

</details>
