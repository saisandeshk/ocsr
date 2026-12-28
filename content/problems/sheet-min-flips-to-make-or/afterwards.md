<details>
<summary>`a | b` should become `c`. What does each bit cost when `c` has a 0 there, and what when it has a 1?</summary>

For a 0 both bits must be 0, so every 1 costs a flip, up to two. For a 1 a single 1 is enough, so it costs one flip only if both are 0.

</details>

<details>
<summary>Why may you look at each bit by itself?</summary>

AND, OR and XOR have no carry: a place in the result depends only on the same place in the inputs. For addition that would be wrong.

</details>
