<details>
<summary>You merge `k` sorted lists with `n` numbers in all. Which values can be the next one, and which data structure does that suggest?</summary>

Only the first one left in each list, so there are `k` candidates. A heap hands out the smallest and takes in the next in $\log k$ steps: $n \log k$ in all.

</details>

<details>
<summary>Why is it slower to merge the lists into one growing result, one after the other?</summary>

The first list is copied again in every merge. For lists of equal length that adds up to about $nk/2$ steps. Merging them in pairs, and the results in pairs again, comes to $n \log k$.

</details>
