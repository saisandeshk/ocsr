<details>
<summary>You want to attend as many activities as possible. Which plan fails for `1-4`, `3-5`, `4-7`?</summary>

The shortest first: `3-5` blocks both others, so you get one instead of two. The one that ends first leaves the most time, and that is the only thing that matters.

</details>

<details>
<summary>Each activity now has a value, and you want the largest total. Why does the rule about the earliest end fall?</summary>

One long activity can be worth more than two short ones. Sorting by end still helps, but at each activity you have to compare taking it with leaving it out: dynamic programming.

</details>
