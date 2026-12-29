---
name: raft-vote
title: Who may lead, and who votes for whom? (Raft, leader election)
tags: [distributed-systems, consensus]
difficulty: Advanced
---

## Statement

Several servers keep the same list of commands, the *log*. One of them leads and tells the others what to append. If it dies, the rest have to agree on a new leader, over a network that loses, delays and doubles messages. Two leaders at the same time would destroy everything. A leader that lacks commands which were already confirmed would be no better.

Raft solves this with numbered *terms*. A term begins with an election, and each server gives at most one vote in it. Whoever gets the votes of more than half of all servers leads for this term. Since two majorities always have a server in common, there cannot be two.

A server that has heard nothing from a leader for a while starts an election. Here you write the three steps. `Server`, `Request` and `Reply` are given. `server.log` is a list with the term of each command, the oldest first.

- `stand(server)`: the server starts an election. Its term goes up by one, it becomes a `"candidate"` and votes for itself. Return the `Request` that goes to all others, with the length of its log and the term of its last entry (0 for an empty log).
- `vote(server, request)`: a request arrives at the server. Return a `Reply` with the term of the server and whether it gives its vote.
- `count(server, voter, reply)`: a reply arrives at the server, sent by `voter`. With enough votes, the server becomes the `"leader"`.

A server gives its vote if the request belongs to its own term, if it has not voted for anybody else in this term, and if the log of the candidate is *at least as good* as its own: the last entry has a larger term, or the terms are equal and the log is not shorter.

Whoever hears of a larger term in a request or a reply takes it over at once, before anything else. They become a `"follower"`, and have not voted yet in this new term.

### Example

Five servers were at work in the terms 1 to 3. The server d has the longest log. It led in term 2 and was cut off after that.

```python
logs = {"a": [1, 1, 2, 3], "b": [1, 1, 2, 3], "c": [1, 1, 2, 3],
        "d": [1, 1, 2, 2, 2, 2], "e": [1, 1]}
servers = {name: Server(name, 5, log, term=3) for name, log in logs.items()}

def election(name):
    server = servers[name]
    request = stand(server)
    for other in "abcde".replace(name, ""):
        count(server, other, vote(servers[other], request))
    print(name, server.role, server.term, sorted(server.votes))

for name in "deb":
    election(name)
```

```text output
d candidate 4 ['d', 'e']
e candidate 5 ['e']
b leader 6 ['a', 'b', 'c']
```

The longest log does not win. The entry of term 3 is on three of five servers, so it counts as confirmed, and d does not have it. A majority refuses d.

### Rules

- `server.size` is the number of all servers, the own one included. With only one server, it becomes leader in `stand`.
- `server.votes` is the set of those who voted for the server in its current election. It is empty for everybody else, and does not change anymore once the server leads.
- Messages may arrive late, twice, or not at all. Whoever asks a second time in the same term gets the same answer. An old reply must not count for a new election.
- A candidate or leader that takes over a larger term is a follower with no votes.
- `stand` may be called at any time by a follower or a candidate.

### Hints

<details>
<summary>Hint 1: one helper for the larger term</summary>

Two of the three functions begin with the same step: is the term that has arrived larger than the own one? Write it once.

</details>

<details>
<summary>Hint 2: comparing two logs</summary>

"The larger term of the last entry, and with equal terms the greater length" is the order in which Python compares pairs.

</details>

## Theory

### Why does the new leader have everything that was confirmed?

An entry is confirmed when the leader that wrote it has brought it to a majority in its own term. Every later leader was elected by a majority. These two majorities have at least one server in common. This server had the entry *before* it voted, because after the vote, its term was larger, and it would have refused the old leader. And it gave its vote only to somebody whose log is at least as good as its own.

If the last terms were equal, then both logs come from the same leader and the longer one contains the shorter one. If the term of the candidate is larger, its last entry was written by a later leader. This one had the entry already (by the same argument, applied to its own election), and whoever took over its last entry has everything before it as well. So in both cases the candidate has the confirmed entry.

The words "in its own term" are needed. What happens without them is shown in [the problem about the leader](raft-leader).

## Explanation

The vote and the term have to be on the disk *before* the reply goes out. Assume that a server votes for a, is restarted and has forgotten it. Then it votes for b in the same term, and both a and b may have three votes of five. Such an error hardly ever shows up in a test. The set of the votes, on the other hand, may be lost. In the worst case, the election has to be repeated.

One is tempted to compare only the length of the logs. The example shows what happens then: d would win and overwrite a confirmed command.

A tie is possible. If two servers start at the same moment, each may get two votes, and nobody has three. Nothing breaks, but nothing goes on either. So each server waits for a random time before it starts an election, in the original paper between 150 and 300 milliseconds. One of them is almost always clearly the first.

In the example, the server e raised the term without any chance of winning. A server that was cut off for an hour does this again and again, and when it comes back, its high term pushes the leader out of office. Many implementations therefore ask first, without raising the term: "would you vote for me?"

The leader of an old term may still be alive and not know that it has been replaced. It cannot confirm anything, since a majority already has a larger term and [refuses its messages](raft-append).

## Afterwards

<details>
<summary>Why can there be only one leader in a term?</summary>

It needs the votes of a majority, and each server votes only once per term. Two majorities would have a server in common that had voted twice.

</details>

<details>
<summary>When does a server in Raft refuse its vote though it has not voted yet?</summary>

If its own log is better: its last entry has a larger term, or the terms are equal and its log is longer.

</details>

<details>
<summary>What has to be on the disk before a server answers a request for its vote?</summary>

The current term and for whom it voted. Otherwise it could vote twice in one term after a restart.

</details>
