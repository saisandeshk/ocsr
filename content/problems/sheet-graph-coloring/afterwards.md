<details>
<summary>In a search for a coloring, three colors are free for the first node. Why is it enough to try one?</summary>

The colors have no names that matter: every solution stays one when they are exchanged. In the same way, at any node it is enough to try the colors in use and one new one.

</details>

<details>
<summary>For two colors there is a quick way, for three none is known. What is different?</summary>

With two colors the first node decides all others it is connected with, so nothing has to be tried. With three, a neighbor still has two choices, and these multiply along the graph.

</details>

<details>
<summary>In which order do you color the nodes to notice dead ends early?</summary>

Those with the fewest colors left first, or those with many neighbors. A search becomes small when its hardest decisions stand at the top.

</details>
