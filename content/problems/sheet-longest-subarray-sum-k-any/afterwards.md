<details>
<summary>For the longest run with sum `k` you store positions of prefix sums. Which position of a sum that comes up twice?</summary>

The first one, since the run then reaches back as far as possible. For the shortest run it is the last one. To count the runs you store how often it came up.

</details>

<details>
<summary>Why does the dictionary for the longest run start with `{0: -1}`?</summary>

The empty prefix ends before index 0. A run that begins at index 0 and ends at `i` then has the length `i - (-1)`, without a case of its own.

</details>
