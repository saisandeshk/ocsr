<details>
<summary>One argument of the recursive call decides whether a value may be used again. Which?</summary>

The start: `go(j, ...)` allows `a[j]` again, `go(j + 1, ...)` does not. Starting at 0 would give the same combination in every order.

</details>

<details>
<summary>Why may the loop `break` at the first value that is too large?</summary>

The candidates are sorted, so all behind it are too large as well. Cutting branches early is what makes a search like this fast enough.

</details>
