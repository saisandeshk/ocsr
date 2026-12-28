<details>
<summary>Adding `v` to a whole range should take few steps. What do you store instead of the values?</summary>

The differences between neighbors. A range changes them at two places, `+v` at its start and `-v` behind its end, and the value at `i` is the sum of all differences up to `i`.

</details>

<details>
<summary>When do you need no Fenwick tree for this?</summary>

When all additions come before the first question. Then write the two changes into an ordinary list and build the prefix sums once.

</details>

<details>
<summary>Why is `-v` added at `right + 1` and not at `right`?</summary>

The value at `right` still belongs to the range. This is also why the tree has one place more than the list: the range may reach the last value.

</details>
