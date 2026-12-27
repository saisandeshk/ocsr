<details>
<summary>How do you know where a level ends?</summary>

When a round begins, the queue holds exactly one level. Its length at that moment says how many nodes to take out, and what is added meanwhile belongs to the next level.

</details>

<details>
<summary>Why is the queue a `deque` and not a list?</summary>

`list.pop(0)` moves all other entries up by one place, `n` steps each time. `deque.popleft()` takes one step.

</details>
