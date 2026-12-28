<details>
<summary>You remove `k` digits so that the rest is as small as possible. Which digit goes first, and why?</summary>

The first one from the left that is larger than the digit behind it. Numbers of equal length are decided by the first place where they differ, so a smaller digit further left beats everything behind it.

</details>

<details>
<summary>The digits rise all the way, as in `"1234"`, and `k = 2`. What does the loop miss?</summary>

Nothing is ever taken off the stack. The digits still to remove are cut from the end, where the largest ones stand. An input that never triggers the main idea is worth a test.

</details>

<details>
<summary>How do you find the largest number that keeps exactly `m` digits?</summary>

The same stack with the comparison turned around: remove `len(num) - m` digits, each time one that is smaller than the digit behind it. "Best sequence of a given length, order kept" is the sign for it.

</details>
