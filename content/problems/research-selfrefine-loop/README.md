---
name: research-selfrefine-loop
title: Make it better, and keep the best one (self-refine)
tags: [agents, llm]
difficulty: Intermediate
---

## Statement

A language model writes a draft. Asked what is wrong with it, it often finds something, and the next draft is better. So one lets it write, judges, hands the criticism back, and lets it write again. Two things go wrong in practice. The last draft is not always the best one, since a model that mends one thing breaks another. And without a limit, it goes on forever, and every round costs money.

Write `refine(task, write, judge, rounds, patience)`. Two functions are passed in:

- `write(task, draft, criticism)` returns a new draft. In the first round, `draft` and `criticism` are `None`. After that they are the *last* draft and what was said about it.
- `judge(task, draft)` returns the pair `(score, criticism)`. A higher score is better. The criticism is `None` if there is nothing left to say.

Return the triple of the best draft, its score, and the number of drafts that were written. The loop ends as soon as one of these is true:

- the judge has nothing to say about the last draft,
- `rounds` drafts have been written,
- the last `patience` drafts in a row were not better than the best one before them.

### Example

A message has to name the day, the time and the room, in at most 45 letters. The model is a list of drafts that were written before. The fourth one forgets the time while it becomes shorter, and after the fifth it is enough.

```python
def judge(task, draft):
    wanted = "tomorrow", "8:00", "room 12"
    missing = [w for w in wanted if w not in draft]
    if len(draft) > 45:
        missing.append("shorter")
    return 4 - len(missing), ", ".join(missing) or None

drafts = iter(["The meeting has been moved to another time.",
               "Meeting tomorrow at 8:00, and please bring all of your notes.",
               "Meeting tomorrow at 8:00 in room 12, bring your notes.",
               "Meeting in room 12, bring your notes.",
               "Meeting tomorrow, room 12, bring notes.", "Never asked for."])

def write(task, draft, criticism):
    print("to mend:", criticism)
    return next(drafts)

print(refine("invite", write, judge, rounds=10, patience=2))
```

```text output
to mend: None
to mend: tomorrow, 8:00, room 12
to mend: room 12, shorter
to mend: shorter
to mend: tomorrow, 8:00
('Meeting tomorrow at 8:00 in room 12, bring your notes.', 3, 5)
```

### Rules

- Of several drafts with the best score, the first one is returned. A draft with an equal score is not better.
- `rounds` and `patience` are at least 1.
- `judge` is called once for each draft.

### Hints

<details>
<summary>Hint 1: what has to be remembered</summary>

Two drafts: the last one, which is handed back with its criticism, and the best one so far, with its score. And one more number, for the patience.

</details>

<details>
<summary>Hint 2: how many in a row?</summary>

A counter that goes back to 0 whenever a draft is better than all before it.

</details>

## Theory

### When does it help?

The loop is as good as its judge. If the judge is a program, a test suite or a list of rules that can be checked, the score means something, and the loop climbs. If the judge is the same model that wrote the draft, it tends to like what it has written, and to find small faults forever in order to have something to say. In the paper that gave the method its name, models got better at tasks such as writing friendlier answers. At arithmetic they hardly did, since they did not notice their mistakes.

### Why not take the last one?

With a judge that is a little noisy, the best score of ten is partly luck, but it is still a better choice than the last draft. If it matters how good the result really is, it needs a judge that had no part in the choice.

## Explanation

The order in the loop is: write, judge, remember, and only then ask whether to stop. If one asks first, a perfect draft in the last round is thrown away.

The criticism that goes back is that of the *last* draft, because it is the one to be mended. Going back to the best draft instead is a sensible variant. Then the model has to be told what it has tried already, or it makes the same mistake again.

Agents that write code run this loop all day, with the compiler and the tests as judge. The limits are as important there: a program that is "nearly right" after fifteen rounds is mostly on a wrong path, and a fresh start costs less than the sixteenth.

## Afterwards

<details>
<summary>What does a loop of writing and judging need, besides the two?</summary>

A memory of the best draft, since the last one can be worse, and limits: a largest number of rounds, and an end when nothing gets better any more.

</details>

<details>
<summary>When does self-refinement not help?</summary>

If the judge does not notice the mistakes. A model that judges its own arithmetic mostly finds it right.

</details>
