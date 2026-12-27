<details>
<summary>For the largest rectangle that has the height of one bar: which two bars decide how wide it is?</summary>

The nearest lower one to its left and the nearest lower one to its right. The rectangle fills the space between them.

</details>

<details>
<summary>When does the stack know both?</summary>

When the bar is taken off. The bar that pushes it off is the first one on the right that is not higher, and the entry below it is the first lower one on the left. Of several equal bars the last one gets the full width.

</details>

<details>
<summary>What is the 0 behind the last bar for?</summary>

Bars that are still on the stack have nothing lower to their right. The 0 takes all of them off, and no second loop is needed.

</details>
