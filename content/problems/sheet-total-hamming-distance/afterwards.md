<details>
<summary>You need the number of differing bits, summed over all pairs of a list. How do you avoid the pairs?</summary>

Look at one bit place at a time. If `ones` numbers have a 1 there, they differ from each of the others: `ones * (n - ones)` pairs. The sum over the places is the answer.

</details>

<details>
<summary>What is the general idea behind this, for sums over all pairs?</summary>

Exchange the two sums: not "for each pair, all bits", but "for each bit, all pairs". It works whenever the value of a pair is a sum of independent parts.

</details>
