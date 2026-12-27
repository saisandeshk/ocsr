<details>
<summary>One loop runs in the other direction than for items that exist only once. Why is that right here?</summary>

Going up, `best[w - weight]` may already contain this item, and that is what "any number of times" asks for.

</details>

<details>
<summary>The bag has to be exactly full. What changes?</summary>

Only the start. `best[0]` is 0 and all others are minus infinity, so nothing can be built on a weight that was never reached.

</details>
