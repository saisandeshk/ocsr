# Teach it to answer

**Platform** — Python 3 with PyTorch

## Description

Your GPT goes on from whatever it is given. Ask it something, and it goes on with more of the book, and never stops. Write `answer.py`, which goes on training it with questions and answers, until it answers and then is silent.

The questions are there already. The program finds every sentence of the book that names somebody, and puts a question before it. `template` makes one row of a question and its answer, with three signs that no book has. `lesson` says at which places the network shall learn. `reply` asks it, and notices when it is done.

It needs your `gpt.py` and the file `gpt.pt` from the step before.

## Example

```console
$ python3 answer.py
…
=== After 0 steps, of 60 answers 2 name who was asked about, and 0 stop by themselves
Tell me about the Queen.
    "Waways were trying in the baby with the great caring flamingo:-- "I've got to be a day," the Hatter …
…
=== After 200 steps, of 60 answers 58 name who was asked about, and 60 stop by themselves
Tell me about the Queen.
    The Gryphon sat up and rubbed its eyes: then it watched the Queen till she was out of sight: then …
```

Yours will say something else, since its numbers are not quite the same.

**Try first** — Take the row `<ask> Tell me about Alice. <answer> Alice was not a bit hurt. <end>`, and write below every piece what the network should say there. At which of them do you want it to learn, and at which not?

**Go on** — Leave out all rows about the Gryphon while it learns, and then ask about the Gryphon. It answers in a whole sentence, and about somebody else. What has it learned from the hundred sentences, and what not?

## Concepts to learn

1. **A language model goes on, and an answer is one way to go on** <!-- use fine-tuning -->

   After a question the book hardly ever has an answer, so the network has no reason to give one. It is trained further with text in which an answer follows each time. The network, the loss and the steps are the same as before. Only the text is another.

   <details><summary>Review questions</summary>
   <details><summary>Why do so few steps suffice here, when it needed hundreds to write at all?</summary>It can write already. It only has to learn that after the sign <code>&lt;answer&gt;</code> a sentence about the right one follows, and then the end.</details>
   </details>

2. **Signs that no text has mark who speaks** <!-- use chat-template -->

   `<ask>`, `<answer>` and `<end>` are pieces of their own. The network has never seen them, so they mean nothing until it is trained with them. When it is asked something, it must be given the same signs in the same order as in training.

   <details><summary>Review questions</summary>
   <details><summary>How does the program know that the answer is finished?</summary>The network itself says so. <code>&lt;end&gt;</code> is a piece like the others, and it has learned to draw it at the end of a sentence.</details>
   <details><summary>What does it do if you leave out <code>&lt;answer&gt;</code> when you ask?</summary>It has never seen a row like that. It may go on with the question.</details>
   </details>

3. **The mask says what counts** <!-- use loss-mask -->

   It is shown the whole row, and learns only at the places where the next piece belongs to the answer. The others are given the answer -100, which `F.cross_entropy` leaves out. The question is still read. It is only not practised.

   <details><summary>Review questions</summary>
   <details><summary>At which place does it learn to begin the answer?</summary>At <code>&lt;answer&gt;</code>. What it should say there is the first piece of the answer.</details>
   <details><summary>What would it learn without the mask?</summary>To write questions as well, though nobody will ever ask it for one.</details>
   </details>

   **Common misconception** “Now it understands questions.” It has read a little more than a hundred sentences, and knows most of them by heart. A large model has been given far more questions and answers, and brings along what it learned from a large part of what people have written.
