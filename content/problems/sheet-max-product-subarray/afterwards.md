<details>
<summary>For sums one running value is enough. Why do you need two here?</summary>

A negative value turns the smallest product into the largest. So you carry both, the largest and the smallest product of a run that ends here.

</details>

<details>
<summary>What is the trap in updating the two one after the other?</summary>

The second would use the new value of the first. Compute all candidates, then take their maximum and their minimum.

</details>

<details>
<summary>What does a 0 do to them?</summary>

It ends everything before it. Both products become 0, and the next value starts anew, because `x` alone is one of the candidates.

</details>
