<details>
<summary>How do you rotate a list to the left by `k` in place, without a second list?</summary>

Reverse the first `k` values, reverse the rest, then reverse the whole list. `[1, 2, 3, 4, 5]` with `k = 2` becomes `2 1 5 4 3` and then `3 4 5 1 2`.

</details>

<details>
<summary>What does a rotation written with two slices give when `k` is larger than the list?</summary>

The list unchanged: `nums[7:]` is empty and `nums[:7]` is everything. Slices never complain, so `k %= len(nums)` has to come first, and the empty list before that.

</details>

<details>
<summary>A long list is rotated again and again, and read only now and then. How do you avoid moving anything?</summary>

Keep one number, the place where the list begins now. A rotation changes only that number, and a read takes `nums[(start + i) % n]`.

</details>
