<details>
<summary>You can find two values with a given sum in a sorted list in one pass. What does each further value add?</summary>

One loop around it, so `k` values take about $n^{k-1}$ steps: $n^2$ for three, $n^3$ for four. Only the last two values share a pass.

</details>

<details>
<summary>How do you leave the outer loops early, once the list is sorted?</summary>

If the current value with the three next ones is already too large, nothing further to the right fits: `break`. If it is too small even with the three largest, only this value is hopeless: `continue`.

</details>

<details>
<summary>In a language with fixed integers, what goes wrong with the sum of four values?</summary>

It can pass the largest number and turn negative, although each value fits. Python has no such limit. Elsewhere add in a wider type, or compare after moving terms to the other side.

</details>
