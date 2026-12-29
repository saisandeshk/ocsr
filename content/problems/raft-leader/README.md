---
name: raft-leader
title: On most machines, and still not safe (Raft, the commit rule)
tags: [distributed-systems, consensus]
difficulty: Mastery
---

## Statement

The leader sends its log to the others, and [they answer how far they agree](raft-append). As soon as an entry is on more than half of the machines, it can be confirmed, and the client gets its "ok". That is the rule that everybody knows, and it is wrong in one case. An entry that comes from an *earlier* leader can be on most machines and still be overwritten later.

In this problem you write the leader. For each follower, it has two numbers. `next` is the number of the entry that it sends next, a guess that may be wrong. `match` is the number up to which the follower has certainly the same log. This one is never a guess.

Write the class `Leader(others, term, log)`. `others` are the names of the followers, and `log` is the list of entries that the leader has from earlier terms. At the beginning, `next` is the number after the last entry of the log for everybody, and `match` is 0.

- `add(command)` appends an `Entry` with the own term to the log and returns its number.
- `message(name)` returns the `Append` for this follower: all entries from `next` on, with the number and the term of the entry before them, the own term, and the number up to which all is confirmed.
- `on_reply(name, reply)` takes note of a `Reply`. If it has a larger term, another leader has been elected, and `active` becomes `False`. If the follower agreed, both numbers for it move up to `reply.index` or right behind it. If it refused, `next` moves so that `reply.index` is the entry before the new ones.
- `commit` is the number up to which the entries are confirmed, at first 0. An entry is confirmed if it is on more than half of all machines, the leader included, *and if it has the current term*. With it, all entries before it are confirmed too.

`Entry`, `Append` and `Reply` come from the problem before. The entry number $i$ is at `log[i - 1]`.

### Example

Five machines. The leader of term 4 has an entry from term 2, which so far is only on two machines.

```python
leader = Leader("bcde", 4, [Entry(1, "x"), Entry(2, "y")])
print(leader.message("b"))
leader.on_reply("b", Reply(4, True, 2))
leader.on_reply("c", Reply(4, False, 1))
again = leader.message("c")
print(again.before, again.before_term, again.entries)
leader.on_reply("c", Reply(4, True, 2))
print(leader.commit)
print(leader.add("z"))
for name in "bc":
    leader.on_reply(name, Reply(4, True, 3))
    print(name, leader.commit)
```

```text output
Append(term=4, before=2, before_term=2, entries=[], commit=0)
1 1 [Entry(term=2, command='y')]
0
3
b 0
c 3
```

After the second reply of c, the entry y is on three of five machines, and is still not confirmed. When z has reached the majority, both are confirmed at once.

### Rules

- There is at least one other machine.
- Replies may arrive late, twice, or in the wrong order. `match` never goes down, and `next` is always greater than `match`.
- Once `active` is `False`, nothing changes anymore, whatever is called or arrives.
- `message` gives out a new list each time. It must not change if the leader adds something later.
- An entry with the current term can only be put into the log by `add`.

### Hints

<details>
<summary>Hint 1: which number is on more than half of the machines?</summary>

Sort all `match` numbers, together with the length of the own log. The largest number that a majority has reached is at a fixed place in this list.

</details>

<details>
<summary>Hint 2: looking at one entry is enough</summary>

The terms in a log never go down toward the end. If the entry at that place has an older term, then all before it are older too.

</details>

## Theory

### The case in which a majority is not enough

Five machines a to e, and the log of each begins with an entry of term 1.

1. a leads in term 2, writes an entry, and gets it to b only. Then a fails.
2. e is elected in term 3 by c, d and itself. It writes a different entry into its own log at the same place and fails.
3. a comes back, is elected in term 4, and sends its old entry of term 2 to c as well. Now it is on a, b and c, a majority. Assume that a confirms it. Then a fails.
4. e comes back. Its last entry has the term 3, those of b, c and d have the terms 2, 2 and 1. So [they all vote for e](raft-vote), and e replaces the entry of term 2 on all machines by its own.

A confirmed entry has disappeared. The election compares the *last term*, and an entry of term 2 is not protected by being on many machines, as long as somebody with a last term of 3 is around.

Now assume that a, in step 3, also gets an entry of term 4 to a majority. Then e cannot be elected anymore, because a majority has a last term of 4. So the entry with the current term protects itself and everything before it.

## Explanation

The rule sounds like a detail. But this error is the reason why one believes only proofs and systematic tests here. One needs four terms, three failures in the right order and a comeback, in order to see it. By trying things out, nobody finds it.

It has a consequence in practice. A new leader does not know which of the old entries are confirmed, and by the rule it cannot find out by counting. If no new command comes in, everything stands still. So it writes an empty entry with its own term into the log right after the election. As soon as this one is on a majority, everything before it is confirmed.

`next` and `match` look like one number, and one is tempted to save one of them. But one is a hope and the other one is knowledge. `next` starts at the end of the log, because most followers are up to date and then nothing is sent in vain. If one counted with it, entries would be confirmed that nobody has.

The late reply is the second trap. "I agree up to 5" arrives after "I agree up to 8". If `match` went back to 5, nothing would break here, since `commit` does not go down. But the entries 6 to 8 would be sent again. And a late *refusal* must not lead to a `next` that lies before `match`.

## Afterwards

<details>
<summary>When does a leader in Raft confirm an entry?</summary>

If it is on a majority of the machines and was written in the current term. Older entries are confirmed together with it.

</details>

<details>
<summary>Why does a new leader write an empty entry into its log?</summary>

It must not confirm older entries by counting. An entry of its own term on a majority confirms all of them.

</details>

<details>
<summary>What is the difference between the two numbers that a leader keeps for each follower?</summary>

One is a guess of what to send next and may be too large. The other one is what the follower has certainly stored, and only this one counts for confirming.

</details>
