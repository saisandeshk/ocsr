<details>
<summary>In how many bits do two numbers differ? Which two steps answer that?</summary>

XOR marks the places that differ, and then you count ones. For bits, "different" is what XOR says.

</details>

<details>
<summary>The loop `while diff: diff &= diff - 1` gets a negative number in Python. What happens?</summary>

It never ends: a negative whole number has endlessly many ones in front. Cut both numbers to the width you mean first, for example with `& 0xFFFFFFFF`.

</details>
