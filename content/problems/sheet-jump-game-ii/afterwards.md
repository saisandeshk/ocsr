<details>
<summary>The loop is a breadth-first search without a queue. What are its levels?</summary>

The stretch of indexes that need the same number of jumps. `end` is the end of the present one, `far` the end of the next one, and passing `end` costs one more jump.

</details>

<details>
<summary>Why does the loop stop before the last index?</summary>

There you need no further jump. If a level ended exactly there, the loop would count one too many.

</details>
