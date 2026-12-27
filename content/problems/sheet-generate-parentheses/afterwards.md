<details>
<summary>Which two rules, checked while you build, make every finished string valid?</summary>

Write `(` only while fewer than `n` have been written, and `)` only while there are fewer of them than of `(`. Then nothing has to be checked at the end.

</details>

<details>
<summary>How much does that save compared with building every string and keeping the valid ones?</summary>

For `n = 10` there are 1,048,576 strings of 20 characters, and 16,796 of them are valid. Built with the rules, no path ends in a string that is thrown away.

</details>
