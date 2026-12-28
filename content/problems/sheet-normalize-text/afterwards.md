<details>
<summary>A pattern replaces everything outside `a-z0-9` by a space. What happens when you make the text lower case only after that?</summary>

Capitals count as separators: `"Hello World"` becomes `"ello orld"`. The order of the steps in such a cleaning belongs to the task.

</details>

<details>
<summary>How do you put exactly one space between pieces, and none at the ends, in one pass without regular expressions?</summary>

Do not write a space when you see a separator, only remember it. Write it when the next letter comes and something has been written before. Runs, the start and the end are then no cases of their own.

</details>
