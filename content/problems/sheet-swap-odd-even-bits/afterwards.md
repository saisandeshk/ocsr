<details>
<summary>You swap each pair of neighboring bits. Why do two masks and two shifts do it for all pairs at once?</summary>

One mask takes the even places and moves them up, the other takes the odd ones and moves them down. The two results have no place in common, so OR puts them together.

</details>

<details>
<summary>Does it matter whether you mask first or shift first?</summary>

No, but the mask changes: `(n & 0xAAAAAAAA) >> 1` is the same as `(n >> 1) & 0x55555555`. The second form needs only one mask for both halves, which is common in C.

</details>
