<details>
<summary>How do the two heaps share the numbers, and what do you read from them?</summary>

One holds the smaller half with its largest number on top, the other the larger half with its smallest on top. The two tops are the middle of all numbers.

</details>

<details>
<summary>Which two things have to be true after every number?</summary>

Nothing in the lower heap is above anything in the upper one, and their sizes differ by at most 1. Sending each new number through both heaps takes care of the first, and moving one back takes care of the second.

</details>
