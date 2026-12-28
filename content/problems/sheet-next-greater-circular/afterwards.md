<details>
<summary>The list goes around in a circle. Why does the loop run over `2 * n` places but store only the first `n`?</summary>

In the second lap the values only answer those that still wait. If they were stored again, nobody would ask for their answers.

</details>

<details>
<summary>After two laps some places are still on the stack. Which ones?</summary>

Those of the largest value. Nothing is larger, so the answer stays -1, and more laps would change nothing.

</details>

<details>
<summary>Where would you have to start so that one lap is enough?</summary>

Right behind the largest value, so that it comes last. Every other value then finds its next larger one before the end, at the latest there.

</details>
