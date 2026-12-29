---
name: dist-fencing
title: The lock has expired, and its owner does not know it (fencing tokens)
tags: [distributed-systems, concurrency]
difficulty: Intermediate
---

## Statement

A program takes a lock, computes for a while, and writes its result into a file. The lock is only given for ten seconds, so that it does not stay locked forever if the program dies. Then the operating system stops the program for fifteen seconds, in the middle of its work. Somebody else gets the lock and writes. The first program wakes up, and for it no time has passed. It writes too, over the newer result, and is sure of having the lock.

There is nothing that the program could do about it. It can look at the clock before writing and be stopped *after* that. The help has to come from the file. Each time the lock is given to somebody, a number comes with it, larger than all before. Whoever writes shows this number, and the store refuses everybody who comes with an old one. It is called a *fencing token*.

Write two classes. All times are numbers that are passed in.

- `Locks(seconds)` gives out locks for this time.
    - `take(name, who, now)` returns a new token if the lock is free, or `None` if somebody has it. The tokens are 1, 2, 3 and so on, over all names. From `now + seconds` on, the lock is free again by itself.
    - `renew(name, token, now)` extends the time to `now + seconds` and returns `True`, if this token still has the lock. Otherwise it returns `False`.
    - `give_back(name, token, now)` makes the lock free at once, if this token still has it. Otherwise nothing happens.
- `Files()` is the store.
    - `write(name, token, text)` returns `True` and stores the text, or returns `False` and changes nothing, if a larger token has already been used for this file.
    - `read(name)` returns the text, or `None`.

### Example

```python
locks, files = Locks(seconds=10), Files()
ann = locks.take("report", "ann", now=0)
print(ann, locks.take("report", "bob", now=5), locks.renew("report", ann, now=8))
print(locks.take("report", "bob", now=17), locks.take("report", "bob", now=18))
print(files.write("report", 2, "by bob"))
print(files.write("report", ann, "by ann"), files.read("report"))
locks.give_back("report", ann, now=20)
print(locks.take("report", "ann", now=21))
```

```text output
1 None True
None 2
True
False by bob
None
```

Ann has been asleep since second 8. When she wakes up, her write is refused, and she cannot give back a lock that belongs to Bob now.

### Rules

- The same person can ask again while they hold the lock, and gets `None` like everybody else.
- A lock that has run out cannot be renewed, not even if nobody has taken it since.
- The same token may write several times.
- The store knows nothing of the locks, of the clock, or of who is asking. It only sees tokens. Each file has a largest token of its own.
- The clock of `Locks` never goes backward.

### Hints

<details>
<summary>Hint 1: who has the lock?</summary>

For each name, two things are enough: the token of the last one who got it, and until when. Then "does this token still have the lock at the time `now`?" is one question, and all three methods ask it or its opposite.

</details>

## Explanation

The time limit and the token do different jobs. The limit makes sure that things go on if somebody dies. The token makes sure that nothing breaks if somebody was *not* dead. Each of them alone is not enough. Without the limit, one dead program stops all others. Without the token, two of them can be at work.

People often want to repair this with a longer time. Fifteen seconds become sixty, and the error becomes rarer, and is found later. Pauses have no upper limit: a virtual machine is moved to another computer, a laptop is closed, a process waits for a network disk. The messages of the program can be late as well. It has sent its write in time, and the network delivers it a minute later.

So the lock alone does not protect the file. It only makes it *rare* that two are at work, which saves double work. The protection stands where the change happens. This has a consequence that one does not like to hear: a store that cannot compare numbers cannot be protected in this way. Many stores can do something that is good enough: "write only if the version is still 7", as with [the entries in a table of files](lake-table-commits).

The numbers have to grow, also if the server that gives out the locks fails and another one takes over. That is why such services keep them with a majority of several machines. ZooKeeper has `zxid`, etcd a revision, and [the term of a leader](raft-vote) is a fencing token as well.

Does one always need all this? If the lock only keeps two people from sending the same newsletter twice, a plain one with a time limit is fine. If money depends on it, it is not.

## Afterwards

<details>
<summary>Why does a lock with a time limit not guarantee that only one program writes?</summary>

The owner can be stopped for longer than the limit without noticing it. In the meantime, somebody else gets the lock, and afterward both write.

</details>

<details>
<summary>What is a fencing token, and who checks it?</summary>

A number that grows with each time the lock is given out. The store checks it and refuses writes with a smaller number than the largest that it has seen.

</details>

<details>
<summary>Why does it not help to look at the clock right before writing?</summary>

The program can be stopped between the look and the write, or the write can be on its way for a long time.

</details>
