---
name: repl-quorum
title: Three copies, two answers (a quorum, and how the copies meet again)
tags: [distributed-systems, replication, databases]
difficulty: Intermediate
---

## Statement

There is a way to keep several copies without a leader. Whoever writes sends the value to all $n$ copies and is content when $w$ of them have confirmed it. Whoever reads asks $r$ copies and takes the newest answer. If $w + r > n$, then at least one of those asked has the last write, because two such groups cannot miss each other. So a machine may be down, and nobody notices.

But the copy that was down has missed something. There are two ways to make up for it. When a read finds an old answer, it writes the new one back at once (*read repair*). And whoever could not deliver a write keeps a note and tries again later (*hinted handoff*).

A `Node` has `get(key)`, which returns a pair `(version, value)`, or `(0, None)` for a key that it does not know. `put(key, version, value)` stores the pair if the version is larger than the one that is there, and does nothing otherwise. Both raise `Down` if the node cannot be reached. Versions are numbers from 1 on that come from whoever writes, and a larger one is newer.

Write a class `Store(nodes, w, r)`. `nodes` is the list of all $n$ copies.

- `put(key, version, value)` sends the write to all nodes. For each one that is down, it keeps a note. If fewer than `w` have taken it, it raises `Unavailable`.
- `get(key)` asks the nodes in the order of the list until `r` of them have answered. If fewer than `r` answer, it raises `Unavailable`. It returns the pair with the largest version. Before that, it sends this pair to those of the asked nodes that have answered with an older one.
- `deliver()` tries to deliver all notes. Those that still cannot be delivered are kept.

### Example

```python
a, b, c = nodes = [Node(), Node(), Node()]
store = Store(nodes, w=2, r=2)
store.put("x", 1, "old")
a.up = False
store.put("x", 2, "new")
a.up = True
print(a.get("x"), store.get("x"), a.get("x"))

c.up = False
store.put("y", 1, "hello")
c.up = True
print(c.get("y"))
store.deliver()
print(c.get("y"))
```

```text output
(1, 'old') (2, 'new') (2, 'new')
(0, None)
(1, 'hello')
```

The first copy came back with an old value. The read found the new one at the second copy and repaired the first.

### Rules

- A write that raises `Unavailable` is not undone. The nodes that have taken it keep it, and the notes are kept as well. The caller only knows that it is *not certain*.
- Of several notes for the same node and key, it is enough to keep the one with the largest version.
- A node may go down between two calls, also while `get` repairs it. Then the repair of this node is given up, and `get` still repairs the others and returns its result.
- `get` asks no more nodes than necessary, and `deliver` does not call a node for which there is no note.

### Hints

<details>
<summary>Hint 1: the newest of several pairs</summary>

`max` compares pairs by their first part and then by the second. Can the second parts always be compared? Use `key=`.

</details>

<details>
<summary>Hint 2: remember who said what</summary>

For the repair, you need the answers together with the nodes that gave them.

</details>

## Theory

### Why two groups meet

The write is at $w$ nodes, and the read asks $r$ of them. If the two groups had nothing in common, there would be at least $w + r$ different nodes. With $w + r > n$ this is impossible. So at least $w + r - n$ of those asked have the write.

This leaves a choice. With $n = 3$: $w = 3, r = 1$ makes reads cheap, and no node may be missing for a write. $w = 1, r = 3$ is the opposite. $w = r = 2$ allows one node to be missing for both. With $w = r = 1$ everything is quick, and a read can miss the last write.

## Explanation

The overlap is less than one hopes for. While a write is on its way and has reached one node of three, a first reader may see it and a second one, a moment later, may not, since they have asked different pairs. And a write that has *failed* can still be there: it has reached one node, the caller was told "not certain", and the next read finds it and even spreads it. That is why the caller should repeat such a write with the same version. It must not assume that nothing has happened.

The notes make copies equal again quickly after a short absence. If a node is away for hours, the notes would become too many, and they are thrown away. Read repair only helps keys that somebody reads. For the rest, copies compare their whole content from time to time, in [a way that costs little if they are nearly equal](repl-merkle-sync).

Where do the versions come from? Here they are given. Cassandra uses the clock of the writer, and if two people write at the same time, one of the two writes disappears without a word. If one does not want this, one has to be able to see that [two writes did not know of each other](repl-version-vectors).

The method was made known by an article of Amazon about their store Dynamo in 2007. Cassandra, ScyllaDB and Riak work in this way. There, $w$ and $r$ can be chosen for each single request.

## Afterwards

<details>
<summary>Why does a read see the last write if w + r is larger than n?</summary>

The nodes that have the write and the nodes that are asked are together more than there are. So at least one node belongs to both groups.

</details>

<details>
<summary>What are read repair and hinted handoff?</summary>

Read repair: a read that gets an old answer sends the newest one to that node. Hinted handoff: a write that could not be delivered is kept as a note and delivered when the node is back.

</details>

<details>
<summary>A write reports a failure. Can a later read see it nevertheless?</summary>

Yes. It may have reached some of the nodes, only too few of them. Nobody takes it back.

</details>
