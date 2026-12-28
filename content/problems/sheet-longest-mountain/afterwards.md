<details>
<summary>You walk left and right from each peak. Why does that still take only about `n` steps in all?</summary>

A place can lie on the slopes of at most two mountains, and only at the foot between them. After a mountain the search goes on behind its right foot.

</details>

<details>
<summary>How do you find the longest mountain without walking back from a peak?</summary>

Keep two counts while you read: how many steps it has gone up, and how many down since then. When it goes up after a descent, or stays level, both start again. That also works for a stream.

</details>
