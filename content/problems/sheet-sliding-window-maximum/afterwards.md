<details>
<summary>When may you forget a value, although it is still in the window?</summary>

As soon as a larger or equal one comes in behind it. That one stays in the window longer, so the earlier one will never be the maximum again.

</details>

<details>
<summary>In which order are the values in the deque, and why does it hold positions?</summary>

They fall from front to back, so the maximum is at the front. The position tells when the front one has left the window.

</details>

<details>
<summary>What would a heap cost here?</summary>

$n \log n$, because values that have left the window stay in the heap until they come to the top. The deque does it in about $2n$ steps.

</details>
