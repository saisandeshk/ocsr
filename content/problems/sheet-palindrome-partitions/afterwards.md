<details>
<summary>You cut a string in every possible way into palindromes. Which work is worth doing before the search?</summary>

A table that says for every piece whether it is a palindrome. The search asks for the same pieces again and again, and the table is filled once, from short to long, in $n^2$ steps.

</details>

<details>
<summary>For which string is the result as long as it can be?</summary>

For equal letters: every cut is allowed, so 14 letters have $2^{13} = 8192$ ways. If a task wants a list, look at how long it can be, no method is quicker than writing it.

</details>

<details>
<summary>Only the fewest cuts are asked. Why do you give up the search?</summary>

You need no list any more, only one number for each beginning of the string. What was a tree of all ways becomes a table with `n` entries.

</details>
