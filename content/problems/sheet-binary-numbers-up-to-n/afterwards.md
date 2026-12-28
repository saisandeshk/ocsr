<details>
<summary>How does a queue list all binary numbers in rising order?</summary>

Take the front one, then add it with a 0 and with a 1 behind it. The shorter numbers come first, and among equally long ones the order of the parents is kept. It is a walk through a tree, level by level.

</details>

<details>
<summary>You look for the smallest multiple of `n` that is written with zeros and ones only. How does the same queue help?</summary>

Try the numbers in this order, but keep only the remainder modulo `n` and drop those already seen. There are only `n` remainders, so the search ends. For 7 it finds 1001.

</details>
