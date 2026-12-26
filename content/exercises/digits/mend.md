# Mend a network that does not learn

**Platform** — Python 3 with PyTorch and scikit-learn

## Description

`mend.py` is a program like your `read.py`, and somebody else wrote it. It runs to its end without an error. After 30 rounds it reads one digit of ten right, as many as a guess.

Six mistakes are in it, all of them common, and each is one line that is wrong or missing. At the end the program checks itself five times. It prints what came out, and not what should have come out. Find the six, and mend them.

## Example

```console
$ python3 mend.py
1. Three pictures, and what the data says that they are

This is a 0:
    ░░▓▓▓▓░░
    ▒▒████▒▒
      ▓▓██▒▒
      ▒▒██▒▒
      ▒▒██▒▒
      ▓▓██░░
      ▓▓██░░
      ████▓▓
…
2. The loss before the first step: 2.33

3. The loss on ten pictures, after 300 steps with the same ten: 2.36

4. Right on the new pictures, asked twice: 8.9%, 10.6%

5. From the beginning, with all pictures
…
   30                            10.1%               10.3%
```

**Try first** — Write down for each of the five checks what a healthy network would print. Then compare, and only then look at the code.

**Go on** — Put the mistakes back one at a time into the program that works, and write down what each does to the curves in check 5. One of them still ends near 97 percent. That is the kind that nobody finds without the other checks.

## Concepts to learn

1. **A broken network does not say so** <!-- use silent-training-bugs -->

   A program that sorts badly gives a list that is not sorted. A network with a mistake gives numbers that are a little worse, or much worse, and there is no error. So you ask questions to which you know the answer beforehand, and begin with the smallest.

   <details><summary>Review questions</summary>
   <details><summary>Which loss do you expect for ten digits before the first step?</summary>About 2.30, the logarithm of 10. A larger one means that the network is sure of something, and wrong.</details>
   <details><summary>Which loss do you expect on ten pictures after 300 steps with the same ten?</summary>Almost 0. A network with thousands of numbers can learn ten pictures by heart. If it cannot, the learning itself is broken.</details>
   </details>

2. **Look at the data where it enters the network** <!-- use look-at-the-data -->

   What is in the file may be right, and what reaches the network may not. Pictures and digits are two lists, and whatever is done to the order of one has to be done to the other. Three pictures with their digits are enough to see it.

   <details><summary>Review questions</summary>
   <details><summary>Pictures and digits no longer belong together. Can the network still learn ten of them by heart?</summary>Yes. It learns the wrong digits as gladly as the right ones, so the third check does not find this mistake.</details>
   </details>

3. **One mistake can hide another** <!-- use one-change-at-a-time -->

   Change one thing, run the program, and compare all five checks with those from before. A check that gets worse after a mend is no reason to undo it: something that was covered up may have come to light.

   <details><summary>Review questions</summary>
   <details><summary>Why change one thing at a time, when you have already seen three mistakes?</summary>With three changes at once you do not know which of them did what, and whether one of them made things worse.</details>
   </details>

4. **Too good is also a sign** <!-- use data-leakage -->

   If the network reads new pictures as well as those it learned from, down to the last one, ask whether they are new. A picture that is in both lists tests its memory.

   <details><summary>Review questions</summary>
   <details><summary>How can you find out whether a new picture is also among the others?</summary>Compare it with each of them. If the distance to one of them is 0, it is the same picture.</details>
   </details>

   **Common misconception** “The better the number, the better the network.” A number that is better than you can explain is the first thing to look into.
