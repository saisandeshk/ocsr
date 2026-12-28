<details>
<summary>The XOR of a run should be `k`. Which earlier prefix do you look up, and why not `prefix - k`?</summary>

`prefix ^ k`. From `earlier ^ prefix = k` follows `earlier = prefix ^ k`, because XOR undoes itself. The rule is: solve the equation for the earlier prefix, whatever the operation is.

</details>

<details>
<summary>All values are 0 or more. Why does a sliding window still fail for XOR?</summary>

One more value can make the XOR larger or smaller: 4, then `4 ^ 2 = 6`, then `4 ^ 2 ^ 2 = 4`. A window needs a quantity that moves in one direction only.

</details>

<details>
<summary>You want the largest XOR of a run instead of a given one. What does the dictionary no longer do?</summary>

It answers "is there exactly this prefix". Now you ask which earlier prefix differs in the highest possible bits, and a trie over the bits answers that.

</details>
