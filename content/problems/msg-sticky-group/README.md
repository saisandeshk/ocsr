---
name: msg-sticky-group
title: Who reads what, when somebody joins or leaves (consumer groups)
tags: [messaging, streaming, distributed-systems]
difficulty: Intermediate
---

## Statement

A stream of messages is cut into *partitions*, each of which is a log of its own. Several programs share the work. They form a group, and each partition is read by exactly one member. In this way, the messages of one partition stay in order, and nobody has to agree with anybody about single messages.

Then a member crashes, or a new one is started because there is too much to do. The partitions have to be distributed anew. Whoever gets a partition has to load what belongs to it, such as the counters so far or a warm cache, and during this time nobody works on it. So one wants two things at once: everybody has the same amount of work, and as few partitions as possible change hands.

Write `assign(partitions, members, before)`.

- `partitions` is the number of partitions. They are called 0, 1, 2 and so on.
- `members` is the list of the names of all members that are here now.
- `before` is a dictionary from a name to the list of the partitions that this member has had so far. It may contain members who are gone, and lack those who are new.

Return a dictionary from each member to the sorted list of their partitions. Any two members differ by at most one partition, and among all such distributions, as many partitions as possible stay where they were.

### Example

```python
before = {"a": [0, 1, 2, 3], "b": [4, 5, 6, 7], "c": [8, 9, 10, 11]}
print(assign(12, ["a", "b", "c", "d"], before))
print(assign(12, ["a", "c"], before))
print(assign(5, ["a", "b", "c"], {"a": [0], "b": [1, 2, 3, 4]}))
```

```text output
{'a': [0, 1, 2], 'b': [4, 5, 6], 'c': [8, 9, 10], 'd': [3, 7, 11]}
{'a': [0, 1, 2, 3, 4, 5], 'c': [6, 7, 8, 9, 10, 11]}
{'a': [0, 3], 'b': [1, 2], 'c': [4]}
```

When d joins, each of the others gives up one partition, and nine of twelve stay in place. If the partition $p$ belonged to the member number $p \bmod n$, the step from three to four members would move nine of twelve.

### Rules

- There is at least one member. There may be more members than partitions, and then some get an empty list.
- No partition appears twice in `before`. Some may be missing, because the number of partitions has grown or because it is the first distribution.
- If several distributions are equally good, each of them is right.
- `before` is not changed.

### Hints

<details>
<summary>Hint 1: how many for each?</summary>

With 14 partitions and 4 members, two get 4 and two get 3. This is fixed from the beginning. Open is only *who* gets 4.

</details>

<details>
<summary>Hint 2: who gets one more?</summary>

One more place helps to keep a partition only if a member had more than the smaller number before. So look at who had the most.

</details>

## Explanation

A group knows for each partition how far it has read. This number, the *offset*, is stored from time to time. If a member dies, the next one goes on from the last stored number, and what was processed after that is processed a second time. So a distribution of the work always means that some messages are seen twice, and whoever processes them has to be [prepared for this](msg-outbox).

The number of partitions is the upper limit of what helps. With 12 partitions, the thirteenth member has nothing to do. That is why people take more partitions than they need today. In Kafka, one can add partitions later, but with a catch: messages with the same key go to the partition `hash(key) % n`. If $n$ changes, the new messages of a customer land in another partition than the old ones, and their order is lost.

In the first versions, *all* members gave up all partitions before each new distribution, and the whole group stood still, even if a single one changed hands. If a slow member was taken for dead, was thrown out and came back, the group stood still twice. Newer versions let everybody go on with the partitions that they keep.

A member that was thrown out may still be alive and go on writing. Against this, there is a number for each distribution. Whoever stores an offset has to show it, and an old one is refused. This is the same idea as a [fencing token](dist-fencing).

## Afterwards

<details>
<summary>Why is each partition read by only one member of a group?</summary>

Only then do its messages stay in order, and the members need no agreement about single messages. One number per partition says how far the group has read.

</details>

<details>
<summary>What do more members than partitions bring?</summary>

Nothing. The additional ones have no partition. They only wait to step in for somebody.

</details>

<details>
<summary>What happens to messages that a member had processed, but whose offset it had not stored when it crashed?</summary>

The next member begins at the last stored offset and processes them again.

</details>
