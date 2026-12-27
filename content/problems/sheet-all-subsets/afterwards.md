<details>
<summary>How many subsets does a list of `n` values have, and what does that say about a task with `n <= 20`?</summary>

$2^n$, since each value is in or out. For 20 values that is about a million, so trying all of them is what such a limit allows.

</details>

<details>
<summary>Why `out.append(list(current))` and not `out.append(current)`?</summary>

`current` is one list that goes on changing. Without the copy the result holds the same list many times, and in the end it is empty.

</details>

<details>
<summary>Which three lines are the heart of every backtracking search?</summary>

Choose, go on, take it back: `current.append(x)`, `go(...)`, `current.pop()`. After the call everything is as it was before.

</details>
