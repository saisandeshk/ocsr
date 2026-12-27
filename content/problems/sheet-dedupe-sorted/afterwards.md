<details>
<summary>What does the order of the list save you?</summary>

Equal values stand side by side, so one look at the last value you kept is enough. Without the order you need a set of everything seen.

</details>

<details>
<summary>In place, with a writing position `k`: what is `nums[:k]`, and why does writing never destroy something unread?</summary>

It is the finished result so far. `k` grows by at most one for each value read, so it never passes the reading position.

</details>
