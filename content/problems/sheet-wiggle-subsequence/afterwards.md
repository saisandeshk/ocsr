<details>
<summary>The longest sequence that goes up and down by turns: what do you count in the list?</summary>

The changes of direction, and one for the first value. On a long rise only its two ends matter, the values in between can be left out.

</details>

<details>
<summary>Equal neighbors stand between a rise and a rise, as in `[1, 2, 2, 3]`. Why does the direction stay as it was?</summary>

A step of 0 is no turn. If the direction were set back to "none", the second rise would count again, and the answer would be 3 instead of 2.

</details>
