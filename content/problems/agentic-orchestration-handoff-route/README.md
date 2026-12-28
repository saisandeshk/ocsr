---
name: agentic-orchestration-handoff-route
title: Who takes over, and when does nobody? (handoff between agents)
tags: [agents, orchestration]
difficulty: Intermediate
---

## Statement

A customer writes, and the first agent finds out that this is about an invoice. It hands the case over to the agent for invoices. That one sees that the invoice is wrong because of a broken device, and hands it to the agent for devices. And that one says: a wrong invoice, not my business. If nobody watches, the case goes around in a circle until the money for the model is used up.

Every agent is a function `agent(task, notes)`. It returns one of two things:

- `("answer", text)`: the case is closed,
- `("handoff", name, note)`: the agent called `name` should take over, and `note` says why.

`notes` is what all agents share: a list of pairs `(from, note)`, one for each handoff so far.

Write `run(agents, start, task, most)`. `agents` is a dictionary from name to function, and the case begins with `start`. Return the triple `(how, text, path)`. `path` is the list of the names in the order in which they were asked. `how` is

- `"answer"`: an agent has answered, and `text` is its answer,
- `"circle"`: an agent wants to hand the case over exactly as it did before, to the same agent and with the same note. `text` is this note. Nothing new would come of it.
- `"limit"`: `most` agents have been asked without an answer. `text` is empty.

An agent can also name somebody who does not exist. Then the case stays with it: it is asked again, with a new pair in the notes, `("run", "there is no agent X")`, where `X` is the name.

### Example

First a case that goes around in a circle, and then the same agents with one that reads the notes. It sees that the case has been with the others already, and gives it to a person.

```python
def front(task, notes):
    return "handoff", "invoices", "asks about an invoice"

def invoices(task, notes):
    return "handoff", "devices", "the device counts wrong"

def devices(task, notes):
    if len(notes) > 3:
        return "answer", "a person will call you back"
    return "handoff", "invoices", "the invoice is wrong"

def careful(task, notes):
    return "handoff", "devices", f"seen by {len(notes)} so far"

for agent in (invoices, careful):
    agents = {"front": front, "invoices": agent, "devices": devices}
    how, text, path = run(agents, "front", "I pay too much", most=10)
    print(how, "|", text)
    print(*path)
```

```text output
circle | the device counts wrong
front invoices devices invoices
answer | a person will call you back
front invoices devices invoices devices
```

### Rules

- Each time an agent is asked counts for `most`, also when it is asked again. If the last one that is allowed wants to hand over, the result is `"limit"`, unless it is a circle.
- What an agent does with a wrong name is no handoff: no pair with its own note is written, and a wrong name given twice is no circle.
- The agents get a copy of the notes, so none of them can change what the others have written.

### Hints

<details>
<summary>Hint 1: what is a circle?</summary>

It is not enough that an agent is asked a second time. With new notes, it may well know more. What has to be the same, so that nothing new can happen?

</details>

<details>
<summary>Hint 2: remember handoffs</summary>

A set of triples: from whom, to whom, with which note.

</details>

## Theory

### Several agents, or one?

An agent for each subject has a short prompt and few tools, and makes fewer mistakes with them. The price is the seams. At each handoff, the next one knows only what it is told, and most failures of such systems are found there: a note that leaves out the number of the invoice, or two agents that each think the other one is in charge.

So the note is the most important part. "Asks about an invoice" is too little. What was asked, what has been found out, what has been tried, and what is missing: whoever takes over should not have to ask the customer again.

### Why somebody has to watch from outside

Each agent acts sensibly by its own lights. The circle can be seen only by one who sees the whole path. That is why the limits belong into the program around the agents, and not into their prompts.

## Explanation

An unknown name goes back to the agent that gave it, together with the error. It may correct itself, as with a [tool that does not exist](agentic-tool-registry-dispatch). Because it is counted like any other question, an agent that insists on the wrong name runs into the limit.

A real model never writes the same note twice in the same words, so in practice one compares only who hands over to whom, and allows each pair two or three times. That is less exact, and it ends all circles.

## Afterwards

<details>
<summary>Two agents hand a case back and forth forever. Who can notice that?</summary>

Only the program around them, which sees the whole path. It ends the case if the same handoff comes again, or after a fixed number of steps.

</details>

<details>
<summary>What belongs into the note when an agent hands over?</summary>

What was asked, what is known, what was tried and what is missing. The next one knows nothing else.

</details>
