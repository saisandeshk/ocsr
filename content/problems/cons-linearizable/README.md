---
name: cons-linearizable
title: Could it have been a single copy? (checking linearizability)
tags: [distributed-systems, search, testing]
difficulty: Advanced
---

## Statement

A store keeps a value on five machines and promises that nobody notices. It behaves *as if* there were one copy, and as if each read and each write happened at one moment between its call and its answer. This promise is called linearizability. How do you test it? You let several clients work at the same time, note when each call began and ended and what came back, and then ask: is there *any* order of these operations that a single copy could explain?

`Op(start, end, kind, value)` is given. `kind` is `"write"` or `"read"`. For a write, `value` is what was written, for a read, what came back.

Write `explain(ops, initial=None)`. It returns a list with the positions of the operations in `ops`, in an order that explains everything, or `None` if there is no such order. An order explains everything if

- each operation appears exactly once,
- an operation that ended before another one began also comes before it,
- each read returns the value of the last write before it, or `initial` if there is none.

### Example

A write takes from 0 to 10. While it is on its way, three others are reading.

```python
write = Op(0, 10, "write", "new")
early, middle = Op(1, 3, "read", "old"), Op(2, 6, "read", "new")
print(explain([write, early, middle, Op(4, 5, "read", "old")], "old"))
print(explain([write, early, middle, Op(7, 8, "read", "old")], "old"))
```

```text output
[1, 3, 0, 2]
None
```

In the first list, somebody still sees the old value although somebody else gets the new one at the same time. That is fine. In the second list, the new value was already delivered at 6, and a read that begins at 7 gets the old one. With a single copy, this cannot happen.

### Rules

- The operations are in any order. `start < end` for each of them. If one ends in the same moment in which another one begins, both orders are allowed.
- If the answer to a write never came, its `end` is `math.inf`. Perhaps it took effect, perhaps not. If not, it can stand at the end of the order, where nobody sees it. Reads without an answer are not in the list.
- Values are compared with `==` and can be used as keys of a dictionary. Several writes may write the same value.
- If there are several orders, each of them is right.
- There may be some hundred operations, but at most five or six at the same time.

### Hints

<details>
<summary>Hint 1: which one can be next?</summary>

Look at all operations that are not placed yet. Which one of them ends first? Everything that begins after that moment has to wait.

</details>

<details>
<summary>Hint 2: do not go the same way twice</summary>

Assume you have placed the same operations in two different orders, and the value is the same afterward. Then everything that follows is the same too. So a state is the set of the placed operations and the value, and each state has to be looked at only once.

</details>

<details>
<summary>Hint 3: sets as numbers</summary>

An integer whose bit $i$ says if the operation $i$ is placed is a set that can be a key.

</details>

## Theory

### Why it goes quickly though it could take forever

For $n$ operations there are up to $n!$ orders, and in general nobody knows a quick method (the problem is NP-complete). What saves you is that a client waits for its answer before it asks again. With $c$ clients, what is placed of each client is always the first part of its operations.

Moreover, the parts cannot drift far apart. An operation can only be placed if none that is still open ended before it began. So at any moment only the operations around one point in time are in question. For $c$ clients these are about $2^c$ sets, together with the value about $c \cdot 2^c$ states around each point. For 300 operations of 5 clients, about four thousand states remain, out of $300! \approx 10^{614}$ orders.

## Explanation

The real time is what makes this promise so strong. Without the second condition, a store could always answer with the initial value and claim that all reads had come first. That would be an order too, but a useless one. This weaker promise, where only the order of each single client counts, has the name sequential consistency.

A history that can be explained proves nothing about the store. It says that *this time* nothing went wrong. A history that cannot be explained is a proof of an error. For this reason, tools such as Jepsen disturb the network during the test, stop machines and shift clocks, and look for the one bad history. They have found errors in many well-known databases in this way.

It is a frequent misunderstanding that [reading and writing with majorities](repl-quorum) is enough. Then a read during a write may get the new value and a later one the old value, if they ask different machines. This is exactly the second list of the example. It helps if a reader writes back the newest value to a majority before answering.

The unfinished write is the unpleasant part in practice. If a call ran into a time limit, the client does not know if it had an effect. It may still take effect much later. Whoever counts it as "failed" gets false alarms.

## Afterwards

<details>
<summary>What does linearizability promise?</summary>

The store behaves as if there were a single copy, and as if each operation happened at one moment between its call and its answer.

</details>

<details>
<summary>How does a read of the old value after somebody else has already read the new one violate it?</summary>

If the first read had ended before the second one began, the write must have happened before the end of the first read. So the second one has to see it.

</details>

<details>
<summary>How does a checker treat a write that never got an answer?</summary>

As one that may take effect at any time after its start. If nobody ever sees its value, it is placed at the very end.

</details>
