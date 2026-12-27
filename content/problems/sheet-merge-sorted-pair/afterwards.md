<details>
<summary>The two values in front are equal. Why take the one from `a`?</summary>

Then the merge is stable: equal values keep the order they had, since `a` stands before `b` in the list. That is the reason why merge sort is stable, and all it takes is `<=` instead of `<`.

</details>

<details>
<summary>How many comparisons do lists of `m` and `n` values need at most, and at least?</summary>

At most $m + n - 1$: each comparison places one value, and the last one needs none. At least $\min(m, n)$, when all of the shorter list comes first.

</details>
