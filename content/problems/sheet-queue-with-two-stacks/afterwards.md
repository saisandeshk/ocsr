<details>
<summary>A queue is built from an inbox and an outbox, both stacks. Why may you refill the outbox only when it is empty?</summary>

The values in it are older than all in the inbox. Newer ones put on top of them would come out first.

</details>

<details>
<summary>One `pop` may move all values at once. Why is the average still constant, and when does it matter all the same?</summary>

Every value is moved over once in its life. For a whole list of operations that is little work, but a single one can be slow, which matters where each answer has a deadline.

</details>

<details>
<summary>How does this help to know the smallest value in a queue at any moment?</summary>

A stack can carry the minimum of everything below each entry. With two such stacks the minimum of the queue is the smaller of the two tops. That works for any window, too.

</details>
