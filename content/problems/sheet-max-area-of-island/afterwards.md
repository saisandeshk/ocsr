<details>
<summary>Many solutions walk through an island with a function that calls itself. For which grid does that fail in Python?</summary>

For one large island: with 300 by 300 cells the calls can be nested 90,000 deep, and Python stops at about 1,000. A stack of your own has no such limit.

</details>

<details>
<summary>Counting the islands and finding the largest one use the same walk. What do you add for the size, for the edge length, for the shape?</summary>

Only what is done at each cell: count it, count its sides that touch water, or note its position relative to the first cell. Learn the walk once and change the visit.

</details>
