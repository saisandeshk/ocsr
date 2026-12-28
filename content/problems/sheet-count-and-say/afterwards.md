<details>
<summary>Each term says how many equal digits stand together in the one before. Why does no digit above 3 ever appear?</summary>

A 4 would need four equal digits in a row. Read as pairs of "how many" and "which", these hold two neighboring runs of the same digit, and those would have been one run.

</details>

<details>
<summary>Which part of this task do you meet again elsewhere, and what are its two traps?</summary>

Splitting a list into runs of equal values. A loop by hand forgets the last run, and a run must not be mixed up with all occurrences: `"1211"` has three runs, though only two different digits.

</details>
