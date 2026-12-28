<details>
<summary>A letter is on the stack, and a smaller one comes. When may the larger one be taken off?</summary>

Only if it appears again later, since every letter has to be in the result once. The last position of each letter, collected before, answers that.

</details>

<details>
<summary>The next letter is already on the stack. Why do you skip it?</summary>

Every letter above it on the stack was kept for a reason, and moving it further back would not make the result smaller. Without the skip it would appear twice.

</details>

<details>
<summary>Removing `k` digits for the smallest number uses the same stack. What limits the removals there, and what here?</summary>

There a number of removals, here the question whether the letter comes again. "Smallest result with the order kept" points to this stack, and the task says what may be dropped.

</details>
