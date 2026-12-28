<details>
<summary>A `*` may be an opening bracket, a closing one or nothing. What do you keep instead of trying all choices?</summary>

The smallest and the largest possible number of open brackets. A star widens the range by one on both sides, and every number in between is possible too.

</details>

<details>
<summary>Why is the smallest number never allowed below 0?</summary>

A negative number of open brackets is no real choice: that star would rather be nothing. Without the limit the `"*"` alone ends at -1 and is refused.

</details>

<details>
<summary>What do the two tests, `hi < 0` on the way and `lo == 0` at the end, say?</summary>

The first: even with all stars open there is a closing bracket too many. The second: some choice closes everything. Both ends of the range have their own question.

</details>
