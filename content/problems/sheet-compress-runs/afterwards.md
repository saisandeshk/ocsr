<details>
<summary>A loop writes a run down when the next letter is different. Which run does it forget?</summary>

The last one, because no letter follows it. Write it down behind the loop, or let `groupby` find the runs.

</details>

<details>
<summary>Can every text be read back from its compressed form, in which a run of one has no number?</summary>

With letters only, yes. As soon as digits may appear, `"13"` can mean `111` or a 1 and a 3. A code needs a way to tell its own signs from the text.

</details>

<details>
<summary>Why are the pieces collected in a list and joined at the end?</summary>

A string cannot be changed, so `text += piece` may copy everything written so far. For many pieces that can add up to $n^2$ copied characters. One `join` copies each of them once.

</details>
