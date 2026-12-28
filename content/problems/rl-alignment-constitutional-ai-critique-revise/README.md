---
name: rl-alignment-constitutional-ai-critique-revise
title: A model that corrects itself by rules
tags: [alignment, data, agents]
difficulty: Intermediate
---

## Statement

People can say which of two answers they like better, thousands of times. Or they write down a handful of rules, and let a model apply them. In *constitutional AI*, the model gets its own answer back with one rule at a time: does it break this rule? If so, it writes a better version. First and last version then form a pair from which a model can learn, without a person having read either.

The two questions to the model are given as functions:

- `critique(answer, rule)` returns what is wrong with the answer under this rule, or `None` if nothing is.
- `rewrite(answer, rule, problem)` returns a new answer.

Write two functions.

- `revise(answer, rules, critique, rewrite, rounds)` goes through the rules in order. After each problem that is found, it goes on with the new answer at the next rule. This is one round. A new version can break a rule that was fine before, so another round follows, until one finds nothing or `rounds` rounds are over. Return the last answer, and `True` if the last round found nothing, otherwise `False`.
- `preference_pairs(prompts, draft, rules, critique, rewrite, rounds)` builds the data. For each prompt, `draft(prompt)` gives a first answer, which is revised. The pair is a dict with `"prompt"`, `"chosen"` (the revised answer) and `"rejected"` (the first one). A prompt gives no pair if its answer did not change, or if it still breaks a rule at the end.

### Example

Two rules for a message, checked by plain functions instead of a model. Making the message polite makes it too long, and only the second round sees that.

```python
def critique(text, rule):
    if rule == "short" and len(text.split()) > 5:
        return "more than five words"
    if rule == "polite" and "please" not in text:
        return "nobody says please"

def rewrite(text, rule, problem):
    return text.rsplit(" ", 1)[0] if rule == "short" else "please " + text

for rounds in (1, 3):
    first = "send me the numbers now"
    print(revise(first, ["short", "polite"], critique, rewrite, rounds))
```

```text output
('please send me the numbers now', False)
('please send me the numbers', True)
```

### Rules

- `rounds` is at least 1. With no rules at all, the answer is clean as it is.
- A round in which something was found is never the clean one, even if its last version is fine.
- Prompts keep their order.
- `critique` is slow, since it is a call to a model. Never ask it more often than the description above needs.

### Hints

<details>
<summary>Hint 1: remember whether something happened</summary>

Within a round, one variable notes whether a problem was found. What does it say at the end of the round?

</details>

<details>
<summary>Hint 2: which version comes next</summary>

The next rule has to see the new version and not the one that the round began with.

</details>

## Theory

### Where the rules have their effect

A person has to judge every pair again. A rule is written once and applied as often as one likes, and one can read it, discuss it and change it. After a change, the data are made again overnight. That is the real gain, more than the hours of work.

What the method cannot do is go beyond the model that criticizes. A rule such as "do not claim anything that is not true" helps only as far as the model knows what is true. In general, it is easier for a model to see that a finished text breaks a rule than to keep all rules in mind while writing. The whole method lives on this difference.

### Two ways to use the result

The revised answers can serve as examples to [imitate](lm-sft-loss-mask). Or the pairs train a [reward](lm-reward-model-loss), or a model directly with [DPO](lm-dpo-loss). In pairs, both answers come from the same model and deal with the same question. So what differs between them is mostly what the rule was about, and that is what should be learned.

## Explanation

The limit on the rounds is needed because two rules can contradict each other: one makes the text longer, the next one shorter, forever. An answer that is still not clean after three rounds says more about the rules than about the model. It is worth looking at these cases by hand.

Such answers are thrown away here. If they were kept as "chosen", the model would learn from texts that break its own rules.

In the paper that introduced the method, one rule was drawn at random for each revision, from a list of sixteen. That gives more variety and fewer calls, and no promise that the result keeps all rules.

## Afterwards

<details>
<summary>Why does one go through the rules again after a round that has changed something?</summary>

A new version can break a rule that was checked before. Only a round without any finding shows that the last version keeps them all.

</details>

<details>
<summary>What makes a revised answer and its first version a good pair to learn from?</summary>

Both answer the same question in the same style. What differs is mostly what the rule asked for.

</details>
