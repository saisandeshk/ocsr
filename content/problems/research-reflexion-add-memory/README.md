---
name: research-reflexion-add-memory
title: What went wrong goes into the next try (Reflexion)
tags: [agents, memory]
difficulty: Intermediate
---

## Statement

An agent that fails and starts again makes the same mistake again, because it remembers nothing. *Reflexion* gives it a notebook. After each failure the agent writes down in one sentence what it should do differently, and it reads these sentences before the next try. Nothing is trained, and no weight changes. All that is learned stands in the text.

The notebook has to be short, since every sentence in it is read again in each try. That is where it can go wrong.

Write `solve(task, act, check, reflect, tries, remember)`. Three functions are passed in:

- `act(task, lessons)` returns an attempt. It gets the list of lessons, the oldest first.
- `check(attempt)` returns `None` if the attempt is right, and otherwise a text that says what went wrong.
- `reflect(attempt, error)` returns a lesson, one sentence.

Try at most `tries` times. After each failure, add the lesson to the notebook. If the same lesson is there already, it moves to the end, and is not written twice. If there are more than `remember` lessons, the oldest ones go. Return the triple of the attempt that was right, or `None`, the number of tries, and the notebook at the end.

### Example

Packing for a journey. The agent takes what its lessons tell it. At the border, at the train and at the socket it finds out what is missing. With a notebook for two sentences, it forgets the passport as soon as it has learned about the adapter.

```python
def act(task, lessons):
    return ["clothes"] + [lesson.split()[-1] for lesson in lessons]

def check(bag):
    for thing in ("passport", "ticket", "adapter"):
        if thing not in bag:
            return f"no {thing}"

def reflect(bag, error):
    return "next time take the " + error.split()[-1]

for remember in (2, 3):
    bag, tries, lessons = solve("pack", act, check, reflect, 20, remember)
    print(remember, "lessons:", bag, "after", tries, "tries")
print(lessons[-1])
```

```text output
2 lessons: None after 20 tries
3 lessons: ['clothes', 'passport', 'ticket', 'adapter'] after 4 tries
next time take the adapter
```

### Rules

- After the last failed try, the lesson is still written down.
- `tries` and `remember` are at least 1.
- `act` gets a list of its own each time: if it changes the list, the notebook stays as it is.

### Hints

<details>
<summary>Hint 1: the same lesson again</summary>

Take it out if it is there, and then put it at the end. After that, how do you keep only the last `remember` entries?

</details>

<details>
<summary>Hint 2: when is it over?</summary>

As soon as `check` returns `None`. Everything about lessons comes after that question.

</details>

## Theory

### A loop that never ends

In the example, two sentences are not enough, however many tries there are. The agent goes around in a circle: each lesson that comes in pushes out the one that is needed next. It looks as if the agent did not learn, and in truth it forgets as fast as it learns. If an agent fails in turns at the same three places, the size of its notebook is the first thing to look at.

### What makes a lesson useful

"I should be more careful" changes nothing in the next try. "The file has to be closed before it is renamed" does. A lesson is good if somebody who has not seen the failure could follow it. For that, the check has to say *what* went wrong, and not only that something did.

## Explanation

The notebook is a list, and the rules for it are those of a cache that throws out what was not used for the longest time: a lesson that comes up again is fresh again.

In the paper, agents that played through text worlds solved 130 of 134 tasks within twelve tries with their notebooks, while those without one stopped getting better after the seventh. The notebook held one to three lessons. For tasks that need another *kind* of idea, such as a long search, it did not help.

What was learned holds for this task only. To use it for the next one, one has to store it with a note on what it was about, and find it again ([what did we do last time?](agentic-learning-retrieve-similar-trajectories)).

## Afterwards

<details>
<summary>How does an agent learn with Reflexion, although no weight changes?</summary>

After each failure it writes down a lesson in words, and reads its lessons before the next try.

</details>

<details>
<summary>An agent fails again and again at the same three places in turns. What may be the reason?</summary>

Its memory is too short. Each new lesson pushes out one that it needs in the next try.

</details>
