# Read what people wrote

**Platform** — Python 3 with PyTorch and scikit-learn

## Description

Write `read.py`, a network that is shown a digit and says which one it is. The network, the pictures and the table of results are there already. Yours are the three functions that decide whether the result can be believed.

`split` keeps the last pictures back, so that there is something to test the network with. `one_round` goes through all other pictures once, in small handfuls, and learns from each. `right` says how many it reads right.

## Example

The second column is how wrong it is while it learns. The two columns after it are what you came for:

```console
$ python3 read.py
1437 pictures to learn from, 360 kept back

round   loss   right on those it learned from   right on new ones
    0   2.31                            15.4%               12.8%
    1   1.36                            91.5%               80.6%
    2   0.41                            95.7%               87.2%
…
   30   0.02                            99.9%               91.1%

This is a 1. It read a 9, and was 50% sure:

        ▒▒██
    ░░▓▓████
  ▒▒██▓▓▓▓██
    ▒▒  ▒▒██
        ▒▒██
        ▒▒██░░
        ░░██░░
        ▒▒██▒▒
```

**Try first** — The loss in line 0 was measured before the network had learned anything. Work out with a pencil why it is about 2.3. There are ten digits, and it knows nothing.

**Go on** — 13 people wrote these digits, one after another, and most of the last pictures are by people whose hand the network never saw. Mix the pictures before you split them. The share right on new ones goes up from about 92 to about 98 percent, and the network is no better than before. Which of the two numbers would you tell somebody who wants to use it?

## Concepts to learn

1. **A network is judged by what it has never seen** <!-- use held-out-data -->

   After 30 rounds it reads almost all of the pictures right that it learned from. It could have learned them by heart. Only the pictures that were kept back can say whether it has learned to read. The gap between the two columns is what it learned by heart.

   <details><summary>Review questions</summary>
   <details><summary>What does 100 % right on the pictures it learned from say about new ones?</summary>Almost nothing. A table that has stored every picture would do that as well.</details>
   <details><summary>Why must the mean and the spread come from the pictures to learn from alone?</summary>The new ones stand for pictures that nobody has yet. Whatever is worked out from them beforehand would not be known in real use.</details>
   </details>

2. **It learns in small handfuls, in a new order each round** <!-- use mini-batches -->

   One handful of 32 pictures gives a slope that is roughly right. All 1,437 would give the exact one, for 45 times the work. Forty-five rough steps lead further than one exact step. The order is new each time, so that the handfuls are never the same.

   <details><summary>Review questions</summary>
   <details><summary>1,437 pictures, 32 at a time. How many steps are one round, and how large is the last handful?</summary>45 steps, and the last handful has 29 pictures.</details>
   <details><summary>Why is the mean of the 45 losses not quite the mean loss of all pictures?</summary>The last handful is smaller, and its pictures would count for more than the others. Weigh each loss by the number of its pictures.</details>
   </details>

3. **Dropout is on while it learns and off while it is tested** <!-- use train-and-eval-mode -->

   `nn.Dropout(0.2)` leaves out a fifth of the numbers, others each time, so that the network cannot rely on any single one of them. In a test nothing should be left out. `net.eval()` turns it off and `net.train()` turns it on again. Neither does anything else to the network, and each stays in force until the other is called.

   <details><summary>Review questions</summary>
   <details><summary>What do you see if <code>eval()</code> is forgotten?</summary>The same pictures get another share right each time you ask, and the share is lower than the network deserves.</details>
   <details><summary>And if <code>train()</code> is forgotten after a test?</summary>Nothing is left out any more. It goes on learning, without the help that dropout was meant to give.</details>
   <details><summary>Does <code>eval()</code> also stop PyTorch from keeping track of the slopes?</summary>No. That is what <code>torch.no_grad()</code> is for.</details>
   </details>

   **Common misconception** “`net.eval()` tests the network.” It only sets a switch that some layers look at.
