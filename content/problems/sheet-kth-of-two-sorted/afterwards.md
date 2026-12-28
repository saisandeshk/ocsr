<details>
<summary>You want the `k`-th smallest value of two sorted lists and decide how many of the first `k` come from `a`. Between which limits?</summary>

At least `k - len(b)`, because `b` cannot give more than it has, and at most `k` or `len(a)`. A search that starts with these limits never reads outside of a list.

</details>

<details>
<summary>The last value that `a` gives is larger than the first one that `b` keeps. What does that say?</summary>

`a` gives too many: a smaller value was left out while a larger one was taken. The number has to go down. In the other case it has to go up, so each cut tells you the direction.

</details>

<details>
<summary>How do you throw away about `k / 2` values with one comparison?</summary>

Compare the values at place `k // 2` of both lists. The smaller one and all before it in its list belong to the `k` smallest. Set them aside and look for the rest of `k` in what is left.

</details>
