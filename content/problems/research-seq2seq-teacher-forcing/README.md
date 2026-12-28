---
name: research-seq2seq-teacher-forcing
title: Practicing with the solution in hand (teacher forcing)
tags: [translation, training, language-models]
difficulty: Intermediate
---

## Statement

A network that writes a sentence gets at each step the word before, and says the next one. While it learns, its own words are mostly wrong. If it had to go on from them, it would practice on nonsense. So one gives it the *right* word before, whatever it has said itself. This is called *teacher forcing*, and nearly every model of language is trained this way.

Later, when it is used, there is no teacher. The model reads its own words, with its own mistakes in them, and has never practiced that. Between the two lies a mix: at each step, a throw of a coin decides whether the right word is given or the model's own.

Write `run_decoder(step, state, start, targets, teacher, rng)`, which writes one word for each of the $T$ words in `targets`.

- `step(word, state)` is the model. It takes the word before and its state, and returns the pair of the scores for the next word, $(V,)$, and the new state. The model's word is the one with the highest score.
- The first word that it gets is `start`.
- Before each later step, draw one number `rng.random()`. If it is below `teacher`, the model gets the right word from `targets`. Otherwise it gets the word that it has said itself.

Return the model's words, $(T,)$, as an array of whole numbers. With `teacher=1.0` this is teacher forcing, with `teacher=0.0` it runs freely.

### Example

A model has learned to count from 0 to 9 and to begin again. It has a single gap: after 7 it says 4. With the teacher, one word in ten is wrong. How much is it without?

```python
follow = [1, 2, 3, 4, 5, 6, 7, 4, 9, 0]

def step(word, state):
    return np.eye(10)[follow[word]], state

targets = np.arange(1, 41) % 10
for teacher in (1.0, 0.5, 0.0):
    said = run_decoder(step, None, 0, targets, teacher, np.random.default_rng(0))
    print(f"{teacher}: {np.mean(said == targets):.0%}", *said[:24])
```

```text output
1.0: 90% 1 2 3 4 5 6 7 4 9 0 1 2 3 4 5 6 7 4 9 0 1 2 3 4
0.5: 62% 1 2 3 4 5 6 7 4 5 6 7 4 3 4 5 6 7 4 5 0 1 2 3 4
0.0: 28% 1 2 3 4 5 6 7 4 5 6 7 4 5 6 7 4 5 6 7 4 5 6 7 4
```

After its first mistake, the free run is caught in a circle, and never sees 8 and 9.

### Rules

- There is one draw for each step but the first, in every case, also for `teacher` 1 or 0.
- The state goes from step to step, whatever word the model gets.
- If several words have the highest score, the one with the smallest number is said.
- `targets` may be empty. Then the result is empty as well, and `step` is not called.

### Hints

<details>
<summary>Hint 1: what a target is good for</summary>

`targets[t]` is the right answer at step $t$. At which step may the model see it as its input?

</details>

<details>
<summary>Hint 2: two candidates for the next input</summary>

At the end of step $t$, you know the right word and the model's own. One of them becomes `word` for step $t + 1$. So a single variable is enough.

</details>

## Theory

### Mistakes that breed mistakes

Suppose the model is right with a probability of 98% as long as everything before is right. With the teacher this is also its score. In a free run of 50 words, all are right with a probability of $0.98^{50} = 36\%$. What happens after the first mistake is not in the training data at all. The model stands in a place where it has never been, and there it is often worse than 98%.

This gap has the name *exposure bias*. The loss during training does not show it, because it is computed with the teacher.

### What the coin does

If the model gets its own words now and then, it learns to go on from a mistake. *Scheduled sampling* begins with the teacher alone and takes it away little by little. It has a flaw: the targets do not move. When the model has left out a word, the right next word would be another one, but it still gets the old target.

## Explanation

The loop is the same for training and for use, and only the source of the next input differs. In real programs they are two different functions. With the teacher, all inputs are known beforehand: `start`, and then the targets without the last. So a transformer computes [all steps at once](txf-lm-next-token-cross-entropy). Without the teacher, it has to go word by word. This speed is the main reason why teacher forcing has won, and the coin is rarely thrown.

The mistake to watch for is a shift by one. If the model gets `targets[t]` as the input of step $t$, it reads the answer before it speaks. The loss falls to 0, and the model is worthless.

Large models suffer less from the gap: they are wrong more rarely, and their training texts contain mistakes that somebody corrects later. Training with rewards, where the model is judged by [what it has written itself](rl-alignment-policy-gradient-loss), closes the gap for good.

## Afterwards

<details>
<summary>What does a model get as its input at step $t$ under teacher forcing?</summary>

The right word of step $t - 1$, whatever the model itself has said there.

</details>

<details>
<summary>What is exposure bias?</summary>

During training the model only sees right words before it, during use its own ones. It has never practiced going on from a mistake.

</details>

<details>
<summary>Why are transformers trained with teacher forcing, in spite of this?</summary>

All inputs are known beforehand, so all steps can be computed at once. Running freely needs one pass for each word.

</details>
