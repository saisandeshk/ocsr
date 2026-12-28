<details>
<summary>22 numbers have four million subsets. What does cutting the list into two halves change?</summary>

Each half has only 2048. For every subset of one half you look up in a dictionary how many of the other fit. The work falls to about the root.

</details>

<details>
<summary>Exactly `k` numbers have to be chosen. What does the dictionary need as its key?</summary>

The size and the sum together. Whatever the second half has to know about the first belongs into the key, and nothing else.

</details>

<details>
<summary>Why does the loop run over `list(states.items())` and not over the dictionary itself?</summary>

New entries are added on the way. Python stops with an error when a dictionary changes its size in a loop, and without that a number could be taken twice.

</details>
