<details>
<summary>You want the `k` smallest sums of one value from each of two sorted lists. Which sorted lists are you merging?</summary>

One for each value `a`: the sums `a + b` for rising `b`. The heap holds the next unread sum of each.

</details>

<details>
<summary>Why are the first `k` values of the first list enough to begin with?</summary>

A sum from a later row has at least `k` sums before it that are not larger: the first ones of the rows above.

</details>

<details>
<summary>After taking out the pair `(i, j)`, only `(i, j + 1)` goes in. What would happen if `(i + 1, j)` went in as well?</summary>

Most pairs would come in by two ways, and you would need a set to tell. Give each pair exactly one way to be made, and there are no doubles.

</details>
