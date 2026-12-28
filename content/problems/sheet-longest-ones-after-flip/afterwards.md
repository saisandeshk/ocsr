<details>
<summary>One 0 may become a 1. Which two numbers take the place of a sliding window?</summary>

The length of the run of ones that ends here, and the length of the run right before the last 0. Together with that 0 they are the longest run through it.

</details>

<details>
<summary>Two zeros stand side by side. How does the loop notice that the run before them no longer counts?</summary>

At each 0 the current run becomes the previous one, and the current starts at 0. At the second 0 the previous run becomes 0 by itself.

</details>

<details>
<summary>Why is the result cut to 32 at the end?</summary>

A number of 32 ones has no 0 to flip, and the `+ 1` would count a bit that does not exist. An input in which there is nothing to change is worth a test in every task with "at most one change".

</details>
