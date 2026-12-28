<details>
<summary>How often do you double 1 until you reach at least `n`, and why is it `(n - 1).bit_length()` and not `n.bit_length()`?</summary>

$\lceil\log_2 n\rceil$ times. A power of two is reached exactly: 8 needs 3 doublings, and `(8).bit_length()` is 4. The two differ only there.

</details>

<details>
<summary>A list that is full moves to a place twice as large. Why do `n` appends still copy fewer than about `2n` values in all?</summary>

The moves copy 1, 2, 4, 8 and so on. Such a sum is always less than twice its last term, and the last term is at most `n`.

</details>

<details>
<summary>A loop starts with `i = 2` and squares `i` in each round. How many rounds until it passes $10^{18}$?</summary>

Six: 4, 16, 256, 65536, $2^{32}$, $2^{64}$. Squaring doubles the number of digits, so the rounds grow like $\log \log n$.

</details>
