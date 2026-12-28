<details>
<summary>Jobs have a start, an end and a profit, and must not overlap. What does `best[i]` mean, and which two cases does it compare?</summary>

The best profit from the first `i` jobs in the order of their ends. Leave job `i` out: `best[i - 1]`. Take it: its profit and the best of all jobs that have ended when it starts.

</details>

<details>
<summary>How do you find in few steps which jobs have ended when this one starts?</summary>

With a binary search in the sorted ends. They are always a front part of the list, so their number says which entry of `best` to read.

</details>

<details>
<summary>You also want to know which jobs were chosen. What do you do?</summary>

Go back from the last entry. If `best[i]` equals `best[i - 1]`, skip the job, otherwise note it and jump to the entry before its start. The table holds the decisions, you only have to read them.

</details>
