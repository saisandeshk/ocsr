<details>
<summary>Values of two kinds should alternate, and there are equally many of each. How do you do it in one pass?</summary>

With two writing positions, one for the even places and one for the odd ones. Each value goes to the position of its kind, which then moves on by 2.

</details>

<details>
<summary>Why does this solution build new lists, and does not swap a wrong value with the next right one?</summary>

A swap throws a value back behind others of its own kind: `[1, 2, 3, -1, -2, -3]` becomes `[1, -1, 3, -2, 2, -3]`, with the 3 before the 2. The order within each kind has to stay.

</details>

<details>
<summary>Why does `zip(pos, neg)` not do for two groups that take turns?</summary>

`zip` ends with the shorter group. For `[1, 2, 3, -1]` the 2 and the 3 are lost. Going up to the longer length and asking each group whether it still has a value keeps them.

</details>
