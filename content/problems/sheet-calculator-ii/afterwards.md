<details>
<summary>`*` and `/` come before `+` and `-`. How does one pass without a stack manage that?</summary>

It keeps the term that is not finished apart from the total. `*` and `/` change that term, `+` and `-` add it to the total and begin a new one.

</details>

<details>
<summary>A calculation is worked out when the next operator comes. Which number is forgotten, and what helps?</summary>

The last one, because no operator follows it: `3+2*2` would give 5. An extra `+` behind the text finishes it. A sentinel at the end often replaces a second copy of the code.

</details>

<details>
<summary>Brackets are added to `+ - * /`. What has to be saved at a `(`?</summary>

The total, the unfinished term and the waiting operator, all three. At the `)` the value of the bracket takes the place of a number. A function that calls itself saves them without a stack of your own.

</details>
