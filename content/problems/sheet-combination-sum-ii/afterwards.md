<details>
<summary>A list has many equal values, and each position may be used once. How do you avoid repeats without comparing neighbors?</summary>

Group the values with their counts. At each value decide how many copies you take, from none to all. Then no two paths give the same combination.

</details>

<details>
<summary>In `[1, 1, 6, 7]` with the target 8 the answer has `[1, 1, 6]` and one `[1, 7]`. What does the skip rule forbid, and what not?</summary>

It forbids beginning a level with the second 1 after the first was tried there. It allows the second 1 right below the first, where it makes a pair.

</details>
