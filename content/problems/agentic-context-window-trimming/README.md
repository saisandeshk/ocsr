---
name: agentic-context-window-trimming
title: The talk gets too long. What goes first? (context window)
tags: [agents, memory]
difficulty: Advanced
---

## Statement

A model has no memory. In each step it reads the whole conversation again, and this must not be longer than its window. After an hour it is. Throwing away the oldest messages is the first idea, and it goes wrong in two ways. The first message says who the model is and what it must not do. And the answer of a tool without the call it belongs to is something that the services refuse with an error.

A message is a dictionary with a `"role"`: `"system"`, `"user"`, `"assistant"` or `"tool"`, a `"text"` and a `"size"` in tokens. The conversation begins with one system message. After it comes a user message, and each further user message begins a new *turn*. A turn has everything that follows until the next one: what the model said, its calls, and the answers of the tools.

Write `trim(messages, limit, keep)`. It returns a new list whose sizes add up to at most `limit`, in this way:

1. As long as the sum is too large, the oldest answer of a tool that is still there is emptied: its text becomes `"[removed]"` and its size 3. The last `keep` answers of tools are never emptied.
2. If this is not enough, whole turns are taken out, the oldest first, as long as the sum is too large. The last turn always stays.
3. If it is still too large, it is a `ValueError`.

### Example

```python
def m(role, text, size):
    return {"role": role, "text": text, "size": size}

talk = [m("system", "You help.", 10), m("user", "Read a.txt", 5),
        m("assistant", "call read a", 5), m("tool", "(a long file)", 400),
        m("assistant", "It is about bees.", 10), m("user", "And b.txt?", 5),
        m("assistant", "call read b", 5), m("tool", "(another file)", 300)]
for limit in (1000, 400, 325):
    print(limit, [f"{x['role'][0]}{x['size']}" for x in trim(talk, limit, keep=1)])
```

```text output
1000 ['s10', 'u5', 'a5', 't400', 'a10', 'u5', 'a5', 't300']
400 ['s10', 'u5', 'a5', 't3', 'a10', 'u5', 'a5', 't300']
325 ['s10', 'u5', 'a5', 't300']
```

### Rules

- What was emptied in the first step stays empty, also if a turn is taken out later.
- An answer of 3 tokens or fewer is not emptied. That would win nothing.
- Neither the list nor the messages that are passed in are changed.
- `keep` can be 0.

### Hints

<details>
<summary>Hint 1: copies first</summary>

Make a new dictionary for each message before you change anything. Then the first step can write into them.

</details>

<details>
<summary>Hint 2: turns as lists</summary>

Cut the messages behind the first one into a list of lists, a new one at each user message. Taking out a turn is then taking the first of them away.

</details>

## Theory

### Why the answers of tools go first

They are long, and they can be had again. A file that was read an hour ago is still on the disk, and the model can read it once more if it needs it. That it *has* read it, and what it made of it, stands in the messages around it. What a person has said cannot be had again.

In a long run of an agent, most of the window is taken up by old tool answers. Emptying them often wins nine tenths of the room, and the course of the conversation stays readable.

### A turn is the smallest piece

A call and its answer belong together. So do a question and what was said to it. If one takes out whole turns, no loose ends are left. The conversation then begins with a user message again, as the services want it.

## Explanation

The last few answers are protected, since the model is mostly at work with them.

What is lost here is lost. The usual next step is to have the model write a short summary before the old turns go, and to put it in their place. That costs a call, and it changes the beginning of the text, which has [a price of its own](agentic-rolling-summary-trigger).

Things that must never be lost, such as "never write to the table of customers", belong into the system message or into a file that is read again, and not into a turn that will be gone some day.

## Afterwards

<details>
<summary>A conversation has become too long for the window. What should be removed first?</summary>

Old answers of tools. They are long, and the tool can be called again. What the user said cannot be had again.

</details>

<details>
<summary>Why does one remove whole turns, and not single messages?</summary>

A tool answer without its call, or an answer without its question, makes no sense, and many services refuse it.

</details>
