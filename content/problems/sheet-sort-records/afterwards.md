<details>
<summary>Score from high to low, and names from A to Z among equals. What is the key? And when the descending part is a string, which has no minus?</summary>

`key=lambda r: (-r[1], r[0])`: tuples compare part by part, and the minus turns the numbers around. For a string, sort twice: first by the less important part, then by the more important one with `reverse=True`. Python's sort is stable, so equal ones keep the order of the first pass.

</details>

<details>
<summary>Why is a dictionary from name to score the wrong start here?</summary>

A name can appear in several records, and a dictionary keeps only the last of them. Before you choose a key, look for what may repeat.

</details>
