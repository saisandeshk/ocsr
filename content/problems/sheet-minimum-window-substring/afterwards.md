<details>
<summary>The two ends of the window move for different reasons. Which?</summary>

The right one moves until the window has everything. Then the left one moves for as long as it still has everything, and each window on the way is a candidate.

</details>

<details>
<summary>How do you know in one step that the window has everything?</summary>

Keep the number of letters that are still short, and change it only when a letter reaches the count it needs or falls below it. Comparing two dictionaries in every step costs as much as there are different letters.

</details>

<details>
<summary>What goes wrong with a set of letters for `t = "aab"`?</summary>

It accepts a window with one `a`. The counts matter.

</details>
