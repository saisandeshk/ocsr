<details>
<summary>Jobs of one unit have deadlines and profits. Why does the best paid job take the latest free slot before its deadline?</summary>

It should not block early slots, which others may need. With the jobs (deadline 2, profit 9) and (deadline 1, profit 8), putting the first at time 1 costs you the second.

</details>

<details>
<summary>What does union-find do here, where nothing is connected?</summary>

It answers "which is the next free slot to the left" quickly. A slot that is taken points to the one before it, and long rows of taken slots are skipped in a few steps.

</details>

<details>
<summary>How do you solve it with a heap and no slots at all?</summary>

Go through the jobs by deadline and take each one. When you hold more jobs than the deadline allows, throw out the one with the smallest profit. You decide first and correct later.

</details>
