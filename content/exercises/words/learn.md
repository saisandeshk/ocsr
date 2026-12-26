# Teach a network to write

**Platform** — Python 3 with PyTorch

## Description

`write.py` counts, and where it has never been it knows nothing. Write `learn.py`, a small network for the same task: it sees eight letters and gives a chance to every letter that could come next. Nobody tells it what to look for. It guesses, it is told how wrong it was, and all its fifty thousand numbers are changed a little for the better, thousands of times.

The network itself is there already. Yours are the three parts that make it learn. `questions` turns the book into questions with answers. `step` does one small change. `write` lets the network write.

## Example

At the beginning it knows nothing, and every letter is as likely as any other. A little later it has found out what a word looks like, and that a quotation mark is closed again. How many letters it wavers between is measured on the last tenth of the book, which it never gets to see:

```console
$ python3 learn.py
=== After 0 steps it wavers between 73.0 letters
CHAPTER LRI'rmjQhVbRE[JJLBu
PxlmhwvS!ErX'WTguPfk;KRD-;h;F;mllUnJ*Vb[HNKAkP
…
=== After 4000 steps it wavers between 5.4 letters
CHAPTER IIm wa!"

"--an then muchming hale of the rastance--als
wor, however. So pey protlle! Whengever but it? Whan.
…
```

**Try first** — Before you write `step`, say in one sentence each what these four lines do: `net(asked)`, `F.cross_entropy(…)`, `loss.backward()`, `optimizer.step()`. Which of them changes the network?

**Go on** — Print next to the new pages how much it wavers on pages it has seen. Then give it 20,000 steps: press the small arrow beside Run and write `book.txt 20000` under Arguments. At some point the first number goes up again while the second goes on falling. What is the network doing then?

## Concepts to learn

1. **A tensor is a row or a table of numbers** <!-- use tensors-and-shapes -->

   `torch.tensor([[5, 6], [6, 7]])` is a table with two rows and two columns, and its `.shape` says so. You cut a piece out of a tensor as you do with a list: `text[3:11]` is eight letters from place 3 on. `torch.stack(rows)` makes one table of a list of rows that are equally long. And `.item()` makes an ordinary number of a tensor that holds only one.\
   **Also** — [PyTorch · Tensors](https://docs.pytorch.org/tutorials/beginner/basics/tensorqs_tutorial.html)

   <details><summary>Review questions</summary>
   <details><summary>What is the shape of <code>torch.tensor([[5, 6, 7]])</code>?</summary>(1, 3): one row with three numbers. Without the inner brackets it would be (3), and no table.</details>
   <details><summary>The network is given 256 rows of eight letters. What is the shape of its answer?</summary>(256, 68): for each row a score for every letter.</details>
   </details>

2. **A network is a function with numbers that can be changed** <!-- use parameters-of-a-network -->

   Eight letters go in, 68 scores come out, and what happens between them is multiplying and adding with about fifty thousand numbers, its parameters. At first they are drawn at random. Whatever it can do in the end lies in those numbers.\
   **Also** — [3Blue1Brown · But what is a neural network?](https://www.youtube.com/watch?v=aircAruvnKk)

   <details><summary>Review questions</summary>
   <details><summary>Where is what a network has learned?</summary>In its parameters. The formula stays the same from the first step to the last.</details>
   <details><summary>What does <code>nn.Embedding(68, 16)</code> hold?</summary>A table with 16 numbers for each of the 68 letters. They are learned like all others.</details>
   </details>

3. **The loss says how wrong a guess was** <!-- use cross-entropy-loss -->

   Softmax turns the scores into chances that add up to 1. Cross-entropy looks at the chance that the right letter was given, and is the larger the smaller that chance was. `F.cross_entropy` does both, so it is given the scores as they are. When the network writes, you need the chances themselves: `F.softmax(scores, dim=-1)` gives them, and `torch.multinomial(chances, 1)` draws the number of one letter by them.

   <details><summary>Review questions</summary>
   <details><summary>What is the cross-entropy when the right letter was given the chance 1?</summary>0. It could not have been better.</details>
   <details><summary>Why is no softmax put before <code>F.cross_entropy</code>?</summary>It is in there already. Twice would flatten the chances, and the network would learn badly.</details>
   <details><summary>With 68 letters and no idea, what is the loss?</summary>log(68), about 4.2. And e to the power of 4.2 is 68 again: it wavers between 68 letters.</details>
   </details>

4. **Backward gives the slope for every number** <!-- use backward-and-optimizer-step -->

   `loss.backward()` works out for each parameter how the loss would change if that number were a little larger. `optimizer.step()` then moves each of them a little to the side where the loss is smaller. PyTorch adds new slopes to those that are still there, so `optimizer.zero_grad()` clears them away first.\
   **Also** — [3Blue1Brown · Gradient descent, how neural networks learn](https://www.youtube.com/watch?v=IHZwWFHWa-w)

   <details><summary>Review questions</summary>
   <details><summary>What does <code>loss.backward()</code> change?</summary>Only the slopes, <code>.grad</code>, of the parameters. The parameters themselves are changed by <code>optimizer.step()</code>.</details>
   <details><summary>What happens without <code>zero_grad()</code>?</summary>The slopes of all steps so far are added up, and the network moves in directions that are long out of date.</details>
   </details>

5. **It has a guess for places it has never seen** <!-- use generalization-by-sharing -->

   A count for `she sa` says nothing about `he sa`. The network works with the same numbers in both, so what it learns at one place helps at others that are like it. That is why it wavers between five letters on new pages, where counting gave many of them no chance at all.

   <details><summary>Review questions</summary>
   <details><summary>Why can a network guess at a place that it has never seen, when a table of counts cannot?</summary>It has no entry for each place. Its numbers are shared by all places, and similar ones get similar guesses.</details>
   </details>
