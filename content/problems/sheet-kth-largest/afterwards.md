<details>
<summary>Quickselect throws one part away after each split. Why is that about `n` steps on average, when quicksort needs $n \log n$?</summary>

It goes on in one part only. With splits near the middle the work is $n + n/2 + n/4 + \dots < 2n$. Quicksort goes on in both parts and pays `n` on every level.

</details>

<details>
<summary>What is its worst case, and what makes it unlikely?</summary>

$n^2$, when the pivot is the smallest or the largest value every time. A random pivot makes that a matter of luck and not of the input. A heap of size `k` always stays at $n \log k$.

</details>
