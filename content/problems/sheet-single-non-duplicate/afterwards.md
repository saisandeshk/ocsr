<details>
<summary>Every value of a sorted list stands there twice, only one stands alone. Which question can be answered with yes up to some place and with no behind it?</summary>

"Does a pair begin at this even index?" Before the single value all pairs begin at even indices, behind it at odd ones. The first even index where it fails holds the single value.

</details>

<details>
<summary>The search for the single value never asks whether a number is larger or smaller. What does it need from the list, then?</summary>

Only that equal values stand side by side. `[5, 5, 2, 9, 9]` works as well. Look at what a search compares, and you know what the input has to promise.

</details>

<details>
<summary>XOR over the whole list also finds the value without a partner. When is that the better way?</summary>

When the pairs are scattered. It reads every value, so for pairs side by side the search with $\log n$ reads wins.

</details>
