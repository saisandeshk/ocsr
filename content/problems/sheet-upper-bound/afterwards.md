<details>
<summary>In a sorted list, for which targets do lower bound and upper bound give the same index?</summary>

For those that are not in the list. A test without the target in it does not show whether you wrote `<` or `<=`. `[1, 2, 3]` with 2 does: 1 and 2.

</details>

<details>
<summary>You have a sorted list of times and want the last entry at or before `t`. Which search is that?</summary>

The upper bound of `t`, less 1. The first entry after `t` stands at the upper bound, and what is before it is not later. If the result is -1, nothing had happened yet.

</details>

<details>
<summary>How do you draw a random index so that index `i` comes up in proportion to `weights[i]`?</summary>

Take the prefix sums and a random whole number `x` from 0 up to, but not including, the total. The first prefix sum above `x` gives the index. With `>=` in place of `>` the first index would get one number too many and the last one too few.

</details>
