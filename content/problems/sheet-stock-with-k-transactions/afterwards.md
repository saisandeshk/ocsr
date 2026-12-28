<details>
<summary>At most `k` trades are allowed. What do you have to know at the end of each day?</summary>

For each number of trades `t`, the best result with a share in hand and the best without one. Buying leads from `free[t - 1]` to `hold[t]`, selling from `hold[t]` to `free[t]`.

</details>

<details>
<summary>When does the limit of `k` trades stop mattering?</summary>

From `k = n // 2` on: every trade needs a day to buy and a later one to sell, so more are never useful. Then all rises are added up, and a gigantic `k` costs nothing.

</details>

<details>
<summary>Why does `hold` begin with minus infinity and not with 0?</summary>

Before the first purchase nobody holds a share. A 0 would say that you own one for free, and the first sale would be pure profit.

</details>
