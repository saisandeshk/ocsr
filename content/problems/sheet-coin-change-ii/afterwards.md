<details>
<summary>You can put the loop over the coins outside or inside. What does each version count?</summary>

Coins outside: combinations, because each is built in one order of the coins. Amounts outside: sequences, where `1 + 2` and `2 + 1` are two.

</details>

<details>
<summary>What does `ways[0] = 1` say?</summary>

There is one way to pay nothing, which is to take no coin. All other ways are built from it.

</details>
