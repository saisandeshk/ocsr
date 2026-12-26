# Let the book write

**Platform** — Python 3

## Description

Write `write.py`, a program that writes new text in the manner of the book. It knows no grammar and no words. All it has is a memory of which letter came next at places like this one.

`learn` goes through the book. For every few letters that stand together, it keeps a list of the letters that came after them. `write` begins with a few letters and draws the next one from the list for them. Then it looks at the last letters again, draws again, and so on.

A letter that came often stands in the list often, and so it is drawn often. That is the whole trick.

## Example

What it writes is new each time. With a longer look back it sounds more like the book, and it knows less and less what to do on a page that it has not read:

```console
$ python3 write.py
=== It looks back 1. Impossible for it on new pages: 0%
Chetler timid
stshe. when s,"Whas tchather thinig "
…
=== It looks back 4. Impossible for it on new pages: 18%
CHAPTER VII.
The Dormouse I'm one, "if I've seemed tone.
…
=== It looks back 6. Impossible for it on new pages: 44%
CHAPTER VI.
Pig and he poured a little pattering how
in the time with the Duchess, there's placed
…
```

**Try first** — Do it by hand for `banana`, looking back one letter. After `b` came what, after `a`, after `n`? Now begin with `b` and write on, with a coin where there is a choice.

**Go on** — Let it look back 12 letters, and search the book for a sentence that it writes. Whose sentence is it? Then let it learn from another text, such as a program of your own.

## Concepts to learn

1. **A language model says what may come next** <!-- use next-token-prediction -->

   A model of language gives, for what has been written so far, a chance to everything that could come next. Text comes out of it by asking again and again. The large models of today do the same as your program, with pieces of words in place of letters, and with a far better idea of what comes next.\
   **Also** — [Shannon · A Mathematical Theory of Communication, section 3](https://people.math.harvard.edu/~ctm/home/text/others/shannon/entropy/entropy.pdf), who did this by hand in 1948

   <details><summary>Review questions</summary>
   <details><summary>How does a program that knows only the next letter write a whole page?</summary>It draws a letter, adds it to the text, and asks again with the new end.</details>
   <details><summary>What do your program and a large language model have in common?</summary>Both give chances for what comes next, and both write by drawing from them again and again.</details>
   </details>

2. **Draw by chance, and do not take the best** <!-- use sampling-versus-greedy -->

   If you always took the most frequent letter, the program would soon go round in a circle: `the the the`. Drawing from the list gives each letter the chance it had in the book.

   <details><summary>Review questions</summary>
   <details><summary>Why does the list keep a letter twice when it came twice?</summary>So that it is drawn twice as often as one that came once.</details>
   <details><summary>What happens when the most frequent letter is taken each time?</summary>The text repeats itself, because the same end always leads to the same letter.</details>
   </details>

3. **More context, fewer examples** <!-- use sparsity-of-counts -->

   With 68 different letters there are 68 possible looks back of one letter, 4,624 of two, and more than twenty million of four. The book has only 143,400 places. The further the program looks back, the more often it comes to a place that it has never seen.

   <details><summary>Review questions</summary>
   <details><summary>Why does text from six letters back look so good?</summary>At most places only one letter ever came next, so the program copies pieces of the book.</details>
   <details><summary>Why does it fail on new pages just then?</summary>Four in ten of the letters there never came next at such a place in what it has read. Counting gives them no chance at all.</details>
   <p><strong>Common misconception</strong> “A model that writes well has understood the text.” This one has only remembered it.</p>
   </details>

4. **Test on pages it has not seen** <!-- use held-out-data -->

   The program learns from the first nine tenths of the book and is tested on the last. On pages that it has read, every model looks good.

   <details><summary>Review questions</summary>
   <details><summary>Why is the last tenth of the book kept away from <code>learn</code>?</summary>To see how the program does on text that it has not read. That is what it will meet later.</details>
   </details>
