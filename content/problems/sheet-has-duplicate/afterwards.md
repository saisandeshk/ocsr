<details>
<summary>What do you ask about each value, and why is a `set` the right thing to keep the earlier ones in?</summary>

"Have I seen this one?" A set answers in about the same time however many values it holds, because the hash of the value says where to look. In a list the question means a comparison with every value, and the whole loop grows like $n^2$.

</details>

<details>
<summary>Extra memory has to stay constant. What do you do, and what does it cost?</summary>

Sort the list in place and compare neighbors, since equal values then stand side by side. That takes $n \log n$ steps instead of `n`. The same trade, memory against order, comes back in many problems.

</details>
