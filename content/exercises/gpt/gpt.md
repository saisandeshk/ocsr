# Build a GPT and let it write

**Platform** — Python 3 with PyTorch

## Description

`gpt.py` is a whole GPT with its heart missing. It cuts the book into pieces, trains, writes, and keeps what it has learned in a file. Yours are the three parts that make it a GPT.

`windows` draws stretches of the book, and for every piece in them the piece that comes next. `Floor.forward` joins the two halves of a floor, looking back and thinking. `attend` is the looking back itself.

Write them in this order, and run the program after each. It works from the first one on, and every part makes it better.

## Example

With all three parts:

```console
$ python3 gpt.py
The book has 54139 pieces, 664 different ones.
The network has 772760 numbers.

=== After 0 steps it wavers between 772 pieces on new pages, 775 on old ones
d began (swith large comerled said whior with ite l ? as offothersaid, I'll ) ving …
…
=== After 600 steps it wavers between 51 pieces on new pages, 14 on old ones
d what it'd have got to be a little hand, as she spoke.
…
As they school frier," said the Queen.
…
It is kept in gpt.pt. Let it go on from your own words: python3 gpt.py write "The Queen "
```

After 600 steps it wavers between about 71 pieces when only `windows` is written, because each place knows no more than its own piece. With the floors it is about 62, and when the floors can look back it is about 51.

**Try first** — `attend` is given `q`, `k` and `v` of the shape `(texts, heads, places, numbers)`. Write down the shape after every operation, before you write the operation. Which of the axes does the softmax go along?

**Go on** — Take the mask out of `attend` and train again. The program now says that it wavers between 1 piece, even on new pages. Look at what it writes, and say what it has learned. Then put the mask back.

## Concepts to learn

1. **One window is many questions** <!-- use next-token-windows -->

   A window of 64 pieces asks 64 times what comes next: after the first piece, after the first two, and so on. The answers are the same stretch of the book, one piece further on. So 32 windows are 2,048 questions, answered in one pass.

   <details><summary>Review questions</summary>
   <details><summary>A text has 10 pieces, and a window has 4. At how many places can a window begin?</summary>At six, 0 to 5. The last one ends at piece 8, and piece 9 is its last answer.</details>
   </details>

2. **Attention is a question to all that came before** <!-- use causal-attention -->

   Every place makes three rows of numbers of itself: what it asks for (`q`), what it can be found by (`k`), and what it gives (`v`). It compares its `q` with every `k`, turns the scores into shares that add up to 1, and gets the `v` mixed in these shares. What comes later has the score minus infinity, and so the share 0.\
   **Also** — [3Blue1Brown · Attention in transformers, step-by-step](https://www.youtube.com/watch?v=eMlx5fFNoYc)

   <details><summary>Review questions</summary>
   <details><summary>Why must a place not see what comes later?</summary>What comes next is the answer that it is asked for. It would copy it, and learn nothing that helps when it writes, where nothing comes later yet.</details>
   <details><summary>Why are the scores divided by the root of the length of <code>q</code>?</summary>A sum of many products lies further from 0 than a sum of few. Without the division one share would soon be almost 1 and all others almost 0, and there would be hardly any slope left to learn from.</details>
   <details><summary>What is left of a row of the scores if the mask hides the place itself as well?</summary>In the first row nothing. Its softmax divides 0 by 0, and everything after it becomes <code>nan</code>.</details>
   </details>

3. **Each floor adds, and takes nothing away** <!-- use residual-stream -->

   `x` goes through all floors. Looking back and thinking both read it, and add what they found. So the way from the last floor to the first stays open for the slopes, and a floor that has nothing to say does no harm.

   <details><summary>Review questions</summary>
   <details><summary>Why must <code>look</code> and <code>think</code> give back as many numbers as they were given?</summary>What they return is added to <code>x</code>, number by number.</details>
   <details><summary>Which of the two lets one place learn something from another?</summary>Only <code>look</code>. <code>think</code> works at every place by itself.</details>
   </details>

   **Common misconception** “A GPT is a different kind of thing from the network that I trained before.” The loss, the slopes and the step are the same. What is new is how the places tell each other something.
