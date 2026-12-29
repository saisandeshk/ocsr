---
name: clock-causal-delivery
title: The answer arrives before the question (vector clocks)
tags: [distributed-systems, messaging]
difficulty: Advanced
---

## Statement

In a group chat, Ann asks "Shall we go to the sea?". Bob reads it and writes "Yes!". Both messages go to Cleo, and because Ann has a bad line, Cleo sees "Yes!" and wonders. The time on the messages does not help, since every phone has its own clock. And if Dan writes something at the same moment without having seen either message, there is nothing wrong with showing it first or last.

What counts is what somebody *had seen* when they wrote. A *vector clock* can express this. It is a dictionary from the name of each member to a number: how many messages of theirs have been seen. A message carries the clock of its sender at the moment of sending, with the message itself already counted.

`Message(sender, clock, text)` is given.

Write a function and a class.

- `relation(a, b)` compares the clocks of two messages. It returns `"before"` if the message with the clock `a` was seen by whoever sent the other one, `"after"` in the opposite case, `"same"` if the clocks are equal, and `"concurrent"` if neither knew of the other.
- `Member(name, names)` is a member of the group. `names` are all members.
    - `send(text)` returns a `Message`. The sender has seen it at once.
    - `receive(message)` takes a message that has arrived and returns the list of the messages that can be shown now, in order. It may be empty, if something is still missing, and may contain messages that came earlier and had to wait.

A message can be shown when everything that its sender had seen has been shown before.

### Example

```python
names = ["ann", "bob", "cleo", "dan"]
ann, bob, cleo, dan = (Member(name, names) for name in names)
question = ann.send("Shall we go to the sea?")
bob.receive(question)
answer = bob.send("Yes!")
other = dan.send("Who has my keys?")

for message in (answer, other, question):
    print(message.sender, "->", [m.text for m in cleo.receive(message)])
print(answer.clock)
print(relation(question.clock, answer.clock), relation(other.clock, answer.clock))
```

```text output
bob -> []
dan -> ['Who has my keys?']
ann -> ['Shall we go to the sea?', 'Yes!']
{'ann': 1, 'bob': 1, 'cleo': 0, 'dan': 0}
before concurrent
```

Bob's answer has to wait, because its clock says that he had seen a message of Ann that Cleo does not have. Dan's message waits for nobody.

### Rules

- Each message reaches every other member at some time, in any order, and possibly several times. A message that was shown or is waiting is not shown a second time. A member may also get back a message of their own and shows nothing then.
- If several waiting messages can be shown, those come first that arrived first. After each one that is shown, the search begins at the front again.
- The clock of a message contains every member, also with 0, and it must not change later on.
- `relation` may get clocks in which names are missing. A missing name counts as 0.

### Hints

<details>
<summary>Hint 1: when is nothing missing?</summary>

Compare the clock of the message with your own, name by name. For the sender, the message has to be exactly the next one. And for all others?

</details>

<details>
<summary>Hint 2: one message can free several</summary>

After a message was shown, your clock has changed, and one that was waiting may be next. Go through those that wait until a whole round brings nothing new.

</details>

## Theory

### The clock says exactly who knew what

For a clock $V$ and a member $i$, $V[i]$ is the number of messages of $i$ that the sender had seen. Since each member shows the messages of another one in order, these are always the *first* $V[i]$ ones. So the clock describes the whole past of the message with one number per member.

Let $a$ and $b$ be the clocks of two different messages. If the sender of $b$ had seen the first message, then also everything that belongs to its past, and so $a[i] \le b[i]$ for all $i$. Conversely, if $a \le b$ in all places, then also in the place of the sender of $a$, and this means that the message was seen. If neither $a \le b$ nor $b \le a$, neither had seen the other.

A single counter for all, a *Lamport clock*, can do only one half of it. It guarantees that whatever was seen has a smaller number. But from a smaller number, one cannot conclude that it was seen.

## Explanation

The rule for showing has two parts, and beginners like to forget one of them. "The next one of this sender" keeps the messages of one person in order. "Not more of the others than I have" makes sure that no question is missing. With the first part alone, Cleo would see "Yes!" at once, since it is Bob's first message.

Nothing is delayed without a reason. The keys of Dan are shown at once, and another member may see them after the question. Both are right, because nobody has said anything about their order. If one wants *the same* order for all, it costs much more, namely an [agreement among the members](raft-append).

There is an assumption in it: every message arrives at some time. If one is lost, all those that depend on it wait forever. So a member who has waited too long asks for what is missing, and the clock says exactly what that is.

The size of the clock is the weak point. It has one number for each member. For a chat with ten people, this is nothing. For a million phones, it is impossible. Then one gives the numbers to the servers and not to the people. The [version vectors of a database](repl-version-vectors) do exactly this: they are the same idea, applied to the copies of a value.

## Afterwards

<details>
<summary>What does a vector clock of a message say?</summary>

For each member, how many of their messages the sender had seen when they wrote. This is the whole past of the message.

</details>

<details>
<summary>How does one see from two vector clocks that neither message knew of the other?</summary>

Each of them is larger than the other in at least one place.

</details>

<details>
<summary>When may a message be shown in causal order?</summary>

If it is the next one of its sender, and if one has seen at least as many messages of all others as its sender had.

</details>
