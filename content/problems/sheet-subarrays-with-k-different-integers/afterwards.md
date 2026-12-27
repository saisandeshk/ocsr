<details>
<summary>Why does one sliding window not count "exactly `k`", and what does?</summary>

A longer window can have `k` different values as well, so the left end does not know where to stop. "At most `k`" works, and exactly `k` is at most `k` less at most `k - 1`.

</details>

<details>
<summary>The longest good window that ends at `right` starts at `left`. How many good ones end there?</summary>

`right - left + 1`, since every shorter one has no more different values and is good too.

</details>
