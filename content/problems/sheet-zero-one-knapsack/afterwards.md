<details>
<summary>Why does the inner loop go from large weights to small ones?</summary>

`best[w - weight]` has to be the value from before this item. Going up, it may already contain the item, which would then be packed twice.

</details>

<details>
<summary>Why not take the items with the best value per weight first?</summary>

They cannot be cut. For a capacity of 10 and items of weight 6, 5 and 5 with values 30, 20 and 20, the best ratio comes first and gives 30, and the other two give 40.

</details>

<details>
<summary>It takes `n * capacity` steps. Why is that not called polynomial?</summary>

The capacity is a number, and its digits are few. One more digit in the input makes the table ten times as long.

</details>
