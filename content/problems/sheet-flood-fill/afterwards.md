<details>
<summary>You recolor an area, and the new color is the old one. What happens without a test for that?</summary>

A cell that was recolored still looks untouched, so its neighbors put it back again and again, and the search never ends. Here the color is the only mark for "done".

</details>

<details>
<summary>When may the input itself serve as the list of visited cells?</summary>

When a visited cell changes into something the search no longer looks for, and the caller agrees that the input is changed. Otherwise keep a grid of marks.

</details>
