---
name: production-streaming-handle-interrupt-input
title: "Stop, I meant something else (messages while the agent works)"
tags: [agents, streaming]
difficulty: Advanced
---

## Statement

An agent has been at work for a minute when you notice that it has misunderstood you. You type a message. What should happen with it? If the agent only reads it at the very end, ten minutes are lost. If everything is broken off at once, half a file has been written. And if you only wanted to add something, there was no need to stop at all.

`steps` is what the agent will do, one step after the other from time 0 on: triples `(name, seconds, can_stop)`. `messages` is a list of triples `(time, kind, text)`, sorted by time. There are three kinds:

- `"stop"`: the work ends. A step with `can_stop` is broken off at this moment. Any other step is finished first. After that, no further step begins.
- `"note"`: something that the agent should know. It reads it as soon as the current step is done, if another step follows.
- `"later"`: a new task for afterwards. It does not disturb the work.

Write `play(steps, messages)`. It returns a pair. The first is the log, a list of triples in the order of time:

| entry | when |
| --- | --- |
| `(time, "done", name)` | a step has ended |
| `(time, "cut", name)` | a step was broken off |
| `(time, "read", text)` | the agent has read a note |
| `(time, "stopped", "")` | the work has ended because of a stop |

The second is a list with the texts of all messages that are left for afterwards, in the order in which they came: those of the kind `"later"`, and all notes that were never read. No message may get lost.

### Example

```python
steps = [("think", 3, True), ("write a.txt", 4, False), ("think", 5, True),
         ("send mail", 1, False)]
messages = [(1, "note", "The file is b.txt"), (4, "later", "Then clean up"),
            (9, "note", "In French"), (10, "stop", "")]
log, left = play(steps, messages)
for entry in log:
    print(entry)
print(left)
log, left = play(steps, [(5, "stop", "")])
print(log, left)
```

```text output
(3, 'done', 'think')
(3, 'read', 'The file is b.txt')
(7, 'done', 'write a.txt')
(10, 'cut', 'think')
(10, 'stopped', '')
['Then clean up', 'In French']
[(3, 'done', 'think'), (7, 'done', 'write a.txt'), (7, 'stopped', '')] []
```

### Rules

- A message at the moment in which a step ends came during this step. A stop in this moment cuts nothing: the step is done, and no other begins.
- Notes are read in the order in which they came, all at the end of the same step.
- A stop after the last step has ended, or when there are no steps, has no effect. If one comes during the last step, or in the moment it ends, the log has the entry `"stopped"`.
- Only the first stop counts. The text of a stop is not kept. Each step takes more than 0 seconds.

### Hints

<details>
<summary>Hint 1: one step at a time</summary>

For each step, first find out when it would end. Is there a stop until then? If there is, the work ends with this step, in one of the two ways.

</details>

<details>
<summary>Hint 2: what is left</summary>

Remember which notes were read, by their places in the list. In the end, everything that is neither a stop nor a note that was read is left.

</details>

## Theory

### Places where it is safe to stop

Between two steps nothing is half done. So this is where an agent reads its messages. Within a step it depends on what the step does. A model that is writing a sentence can be broken off at any time, and so can a search. A program that writes a file, pays or moves money must come to its end, or there is a state that nobody has planned.

So each tool has to say whether it can be broken off. It is no property that one can see from outside.

### Nothing gets lost

A message that comes in the last second, when the agent is about to finish, falls into a gap in many programs: too late for the work and too early for the next task. The person has written it, sees it on the screen, and nobody ever answers. The rule about the second list closes this gap.

## Explanation

Who says of which kind a message is? Looking for words such as "stop" fails with "do not stop" and with "where is the bus stop". Many programs leave it to the person: one key sends a note, another one stops. Or a small and fast model reads the message and decides, while the large one goes on working.

After a stop, the agent should know what was done. The log is what it reads then: the file is written, the mail was not sent. Without it, it would begin from the start and do some things twice.

Reading a note does not undo anything. In the example, "The file is b.txt" comes while the agent is still thinking, and it can change its plan in time. If the note had come two seconds later, `a.txt` would have been written already.

## Afterwards

<details>
<summary>Somebody writes to an agent while it works. When should it read the message?</summary>

Between two steps, when nothing is half done. A request to stop is looked at once, and breaks off those steps that can be broken off without harm.

</details>

<details>
<summary>What happens to a message that comes in the last moment of the work?</summary>

It must not get lost. If the agent could not read it any more, it is kept for the next task.

</details>
