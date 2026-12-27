<details>
<summary>The tank falls below 0 on the way. Why can none of the stations since `start` be the right one either?</summary>

You came to each of them with 0 or more in the tank. Starting there with nothing is no better, so that trip fails at the same place or earlier.

</details>

<details>
<summary>The total of gas less cost is 0 or more. Why does that prove that the last `start` works?</summary>

Every stretch that was given up has a negative sum. So the stretch from `start` to the end has enough left over to pay for all of them.

</details>
