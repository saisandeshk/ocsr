<details>
<summary>A loop runs `while i * i <= n`, and `i` grows by 1. How many rounds is that, and where do you meet such a loop?</summary>

$\lfloor\sqrt n\rfloor$ rounds. It is the loop that looks for divisors: of two factors of `n`, one is at most the root, so nothing beyond the root has to be tried.

</details>

<details>
<summary>The condition stays `i * i <= n`, but `i` doubles in each round. How many rounds now?</summary>

About half of $\log_2 n$, because `i * i` grows by a factor of 4. For a million that is 10 rounds instead of 1000. The step decides as much as the condition.

</details>
