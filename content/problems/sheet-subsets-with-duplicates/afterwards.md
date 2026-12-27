<details>
<summary>`if j > start and a[j] == a[j - 1]: continue`. What goes wrong with `j > 0`?</summary>

It also skips an equal value one level deeper, where it is wanted. `[2, 2]` would never be found.

</details>

<details>
<summary>What does the input need before that test means anything?</summary>

It has to be sorted, so that equal values stand side by side. Then "this value was already tried at this level" is the same as "it equals the one before it".

</details>
