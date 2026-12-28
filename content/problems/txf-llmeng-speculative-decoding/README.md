---
name: txf-llmeng-speculative-decoding
title: Drafts for free, copied from the text
tags: [decoding, inference, strings]
difficulty: Intermediate
---

## Statement

[Speculative decoding](research-spec-acceptance) needs a second, small model that writes ahead. Often there is a cheaper source of guesses: the text itself. Who summarizes a page, corrects a program or answers from a document repeats long pieces of what already stands there. So look for the place where the last few tokens have come up before, and propose what followed there. This is called *prompt lookup*.

The large model then checks the whole draft in one run, since it says for every position which token it would write next. As long as that is the token of the draft, the draft stays. Here the model always takes its most likely token, so the text has to be exactly the one that it would have written alone.

- `lookup_draft(tokens, n, most)`: the last `n` tokens of the text are the key. Find the *latest* earlier place where the key stands, and return the tokens that follow it there, at most `most`. If there is no such place, return `[]`.
- `generate(model, prompt, new, n, most)`: writes `new` tokens after the prompt and returns the whole text and the number of runs of the model. In each round, it makes a draft, runs the model once on the text with the draft, keeps the draft up to the first token that the model does not agree with, and then adds one token of the model's own.

`model(tokens)` is one run. It returns a list as long as `tokens`, whose entry $i$ is the token that the model writes after `tokens[: i + 1]`.

### Example

This model writes a line of code again with a shorter name. The seventeen tokens take it seven runs.

```python
old = "for i in range ( n ) : total = total + a [ i ] #"
prompt = old.split()
answer = prompt + old.replace("total", "s").split() + ["."] * 9

def model(tokens):
    return answer[1 : len(tokens) + 1]

print(lookup_draft("a b c a b d a b".split(), n=2, most=3))
text, runs = generate(model, prompt, new=17, n=1, most=5)
print(" ".join(text[len(prompt) :]))
print(runs, "runs")
```

```text output
['d', 'a', 'b']
for i in range ( n ) : s = s + a [ i ] #
7 runs
```

### Rules

- The earlier place may overlap with the end: in `a a a` with `n=2`, the key `a a` also stands at the start, and `a` follows it.
- A text with at most `n` tokens has no earlier place, and the draft is empty. A round with an empty draft still gives one token.
- The text has exactly `new` more tokens than the prompt. What a run gives beyond that is cut off.
- `n` and `most` are at least 1. The prompt has at least one token and is not changed.

### Hints

<details>
<summary>Hint 1: where to look, and in which order</summary>

A key of `n` tokens can start at any place from 0 up to one before its own start at the end of the text. Go through these places from the last one backwards and stop at the first hit.

</details>

<details>
<summary>Hint 2: which answer belongs to which token</summary>

Let the text have $L$ tokens. What the model says at position $L - 1$ is to be compared with the first token of the draft. And where stands its opinion on the second?

</details>

<details>
<summary>Hint 3: the token of its own</summary>

After $k$ kept tokens, the model's own token is its answer at position $L - 1 + k$. This is right in both cases: if the draft was wrong there, and if it was used up.

</details>

## Theory

### Why a run can check a whole draft

With a causal mask, a model predicts the next token at every position at the same time. In normal writing, all of these predictions but the last are thrown away, since the tokens after them are known. Here they are what we want: the prediction at each position tells whether the next token of the draft is right.

A wrong token makes everything after it worthless, because those predictions were made for a text that will not exist. So the draft is kept from the front only.

### What it saves

A run over a few tokens more takes hardly longer than a run over one, as long as the memory is the bottleneck and not the arithmetic. So the number of runs is what counts. A run gives at least one token, as without a draft, and at most `most + 1`. If nothing in the text repeats, nothing is lost but the search, which takes microseconds.

## Explanation

The latest place is taken because it is the likeliest to go on in the same way: in a program, the last use of a name says more than the first.

`n` is a balance. With 1, there is nearly always a draft, and it is often wrong. With 4, there is seldom one, and it is mostly right. Real systems begin with a long key and try shorter ones if it is not found.

The outputs are the same because the model has the last word on every token. This holds for any source of drafts, also for a bad one. It only decides how many runs it takes.

With a [cache](inf-kv-autoregressive-cache), the keys and values of the tokens that were thrown away have to be removed again, by setting its length back.

## Afterwards

<details>
<summary>For which tasks does it help to copy drafts from the text?</summary>

Where the answer repeats long pieces of the input: corrected programs, summaries, answers that quote a document.

</details>

<details>
<summary>Can a bad draft make the text worse?</summary>

No. Every token is kept only if the model itself would have written it there. A bad draft costs some time.

</details>

<details>
<summary>Why is a draft kept only up to the first wrong token?</summary>

The predictions after it were made for a text with the wrong token in it. They say nothing about the real one.

</details>
