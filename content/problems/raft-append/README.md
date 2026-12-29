---
name: raft-append
title: Making a log equal to that of the leader (Raft, log replication)
tags: [distributed-systems, consensus]
difficulty: Advanced
---

## Statement

The [leader is elected](raft-vote). Now it sends its commands to the followers. A follower may have been asleep and lack the last hundred. Or it was the leader itself for a moment, and has commands in its log that nobody else ever got. In both cases, its log has to become equal to that of the leader, and nothing that was confirmed may be lost on the way.

Each message therefore says what comes *before* the new entries: at which place they begin, and which term the entry before them has. If the follower does not have this entry, it refuses, and the leader tries again further to the front. If it has it, then everything before is equal too (the section on theory shows why).

`Follower`, `Entry`, `Append` and `Reply` are given. An `Entry` has a `term` and a `command`. Entries are counted from 1, so the entry number $i$ is at `log[i - 1]`. Write `append(follower, message)` with these steps:

1. If `message.term` is smaller than that of the follower, the message comes from a leader that has been replaced. Refuse it. If it is larger, take it over.
2. If the log has no entry with the number `message.before`, or one with a term different from `message.before_term`, refuse. With `before = 0`, there is nothing to compare.
3. Put `message.entries` into the log, from the number `before + 1` on. If an entry with the same number and the same term is already there, it is the same one, and stays. If the term is different, this entry and *all after it* are thrown away.
4. `follower.commit` is the number up to which the entries are confirmed. It becomes the smaller one of `message.commit` and the number of the last entry that this message has shown to be equal. But it never goes down.

Return `Reply(term, ok, index)`. `term` is that of the follower afterward. If all went well, `index` is the number of the last entry that this message has shown to be equal. If it refuses in step 2, `index` is the number that the leader should try as `before` next, the smaller one of `message.before - 1` and the length of the log. If it refuses in step 1, `index` is 0.

### Example

```python
def entries(text):
    return [Entry(int(word[0]), word[1:]) for word in text.split()]

def show(follower):
    return " ".join(f"{e.term}{e.command}" for e in follower.log), follower.commit

f = Follower(term=3, log=entries("1a 1b 2x 2y"))
print(append(f, Append(4, 4, 3, entries("4e"), 3)))
print(append(f, Append(4, 2, 1, entries("3c 3d 4e"), 3)))
print(show(f))
print(append(f, Append(4, 2, 1, entries("3c"), 3)))
print(show(f))
```

```text output
Reply(term=4, ok=False, index=3)
Reply(term=4, ok=True, index=5)
('1a 1b 3c 3d 4e', 3)
Reply(term=4, ok=True, index=3)
('1a 1b 3c 3d 4e', 3)
```

The entries x and y were never confirmed and are gone. The last message is an older one that was late. It must not throw away d and e.

### Rules

- Messages may arrive late, twice, or in the wrong order. A message without entries is a sign of life, and all four steps hold for it too.
- If the follower refuses, its log and `commit` stay as they are. The larger term is taken over even if the follower refuses in step 2.
- The list `message.entries` belongs to the leader and must not be changed.

### Hints

<details>
<summary>Hint 1: the late message</summary>

Do not cut off the log after `before` and append. First look for the first place where the two are really different. If there is none, nothing has to be thrown away.

</details>

<details>
<summary>Hint 2: what does this message prove?</summary>

It proves that both logs are equal up to `before + len(entries)`. The follower may have more, and this message says nothing about it.

</details>

## Theory

### Why one comparison is enough for the whole log

Claim: if two logs have an entry with the same number and the same term, they are equal up to there.

A leader puts only one entry at each number during its term, and there is only one leader for each term. So the same number and term mean the same command. And what stands before it? At the moment when this entry was appended, the follower compared the entry before it. This one had the same number and term too, and so was equal for the same reason. So it goes on to the beginning of the log.

This is an induction that runs along with each message. It holds only because *every* follower makes the check *every* time.

## Explanation

Two errors are found in nearly every first version, and both hide for weeks.

The first one is to cut off the log at `before`. If an old message with one entry arrives after a newer one with three, then two entries disappear that the leader already counts as stored. If it confirms them in this moment, and dies, they are lost although a client got an "ok".

The second one is to set `commit` to the smaller one of `message.commit` and the *length of the log*. The follower may have entries of an old leader at its end, about which this message says nothing. They would be taken for confirmed and be carried out, and then replaced by others.

If a follower lacks a lot, it takes many messages to go to the front one step at a time. The length of the log in the reply makes a jump possible where entries are missing. For the other case, a log with many wrong entries, the follower can also name the first number of the wrong term, so that a whole term is skipped at once.

Before the reply goes out, the entries have to be on the disk. The leader counts this reply as "it is stored there". How the leader counts, and which entries it must not count in this way, is [the next part](raft-leader).

## Afterwards

<details>
<summary>How does a follower know that its whole log agrees with that of the leader?</summary>

It compares the number and the term of one entry, the one before the new ones. If these are equal, all before are equal as well, because the same comparison was made for each of them when it was appended.

</details>

<details>
<summary>What goes wrong if a follower cuts off its log after the compared entry each time?</summary>

A message that arrives late removes entries that a newer one had already brought. The leader has counted them as stored.

</details>

<details>
<summary>Why is the commit number limited by the last entry of the message and not by the length of the log?</summary>

The log may have entries of an earlier leader at its end. The message does not say that they are equal.

</details>
