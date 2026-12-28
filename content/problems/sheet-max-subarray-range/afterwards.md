<details>
<summary>One variable tracks the largest sum of a run. When do you write down where it starts?</summary>

Keep the start of the current run in a variable of its own, and copy it to the result only when the sum beats the best one. A new run that has only begun may never become the best.

</details>

<details>
<summary>Of several best runs the one that starts earliest should win. Where does this rule stand in the code?</summary>

In `current < 0`: a sum of 0 is carried on. With `<=` the list `[1, -1, 5]` gives the run from 2 to 2 instead of 0 to 2. Rules for ties live in the difference between `<` and `<=`.

</details>

<details>
<summary>The list is a circle. How do you find the largest sum of a run that may go over the end?</summary>

What such a run leaves out is a run in the middle, so its sum is the total less the smallest sum of a run. Compare that with the ordinary result. When all values are negative, only the ordinary one counts.

</details>
