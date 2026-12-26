# Agree on a leader

**Platform** — Python 3

## Description

Five machines keep the same data. One of them has to be in charge, because somebody must say what comes first. When that one falls silent, the others choose another. They only have messages for it, and messages get lost, come twice or arrive too late. Whatever happens, there must never be two leaders in the same term.

Write `leader.py`. The world in it is there already: a clock, a network and five machines without a mind. Yours is `Node`, the mind of one machine. It is told that its timer has run out, or that a message has arrived, and it answers with the messages that it wants to send. It never waits, never looks at a clock, and knows nothing but what it was told.

This is the election of Raft, the way to agree that most of today's databases and clusters use. The other half of Raft, in which the leader copies its log, is not a part of this step.

## Example

The world lets the leader lose its power, brings it back, and then breaks a cable, so that the leader is left with only one other machine:

```console
$ python3 leader.py
0.170 s  node 0 asks for votes in term 1
0.181 s  node 0 leads in term 1
1.000 s  node 0 loses its power
1.166 s  node 3 asks for votes in term 2
1.176 s  node 3 leads in term 2
2.000 s  node 0 is back, and knows what is on its disk
3.000 s  a cable breaks: nodes 3 and 4 hear only each other
3.133 s  node 1 asks for votes in term 3
3.152 s  node 1 leads in term 3
5.000 s  the cable is mended
5.011 s  node 3 gives up leading in term 3
In the end node 1 leads.
```

For two seconds there are two leaders here, one in term 2 and one in term 3. Only the second has a majority behind it. With `python3 leader.py 7` two machines ask at almost the same moment, and neither wins.

**Try first** — Play it on paper, with three machines. Each has one vote in each term, and everybody starts in term 0. Let two timers run out at the same moment. Write down who has voted for whom in which term, and go on until somebody leads. What would have gone wrong if one of them had forgotten its vote?

**Go on** — In `world` all machines wait between 0.15 and 0.3 seconds before they ask for votes. Let them all wait exactly 0.2 seconds, and look at the end. Then put the chance back, and make the network so slow that a message needs up to half a second.

## Concepts to learn

1. **More than half of all, and not of those who answer** <!-- use majority-quorum -->

   Three of five are a majority, and so are three others. But any two such groups share a machine, and that machine has one vote in each term. So two can never win the same term. A group that is cut off with two of five elects nobody. It has to wait, and that is right.\
   **Also** — [The Raft paper, section 5.2](https://raft.github.io/raft.pdf)

   <details><summary>Review questions</summary>
   <details><summary>Five machines, and three have no power. Can the other two go on by themselves?</summary>No. They cannot know whether the three are gone or have a leader of their own on the other side of a broken cable.</details>
   <details><summary>How many votes does a leader of four machines need?</summary>Three. Two are only half, and the other two could choose somebody else.</details>
   </details>

2. **The term says whose word is old** <!-- use terms-as-logical-clock -->

   Every election has a number that is higher than the one before, and every message carries the number of its sender. Whoever hears a higher one takes it over and follows. So a leader that was cut off learns at the first answer that the others have moved on. No clock is needed for that.

   <details><summary>Review questions</summary>
   <details><summary>Two machines both believe that they lead. Is something broken?</summary>Not if they are in different terms. The older one cannot reach a majority any more, and steps down as soon as it hears of the newer term.</details>
   <details><summary>Why does a candidate count only votes of its own term?</summary>A vote that was given in an earlier election may have been followed by a vote for somebody else in this one.</details>
   </details>

3. **A vote is a promise, and a promise belongs on the disk** <!-- use persist-term-and-vote -->

   A machine that crashes and comes back has forgotten all that was only in memory. If its vote was there, it votes again in the same term, and two others can both have a majority. So the term and the vote are stored before the answer leaves the machine.

   <details><summary>Review questions</summary>
   <details><summary>Why does a machine not have to remember on its disk that it was the leader?</summary>It comes back as a follower. If the others still wait for it, nobody has been elected in the meantime, and a new election hurts nobody.</details>
   <details><summary>Which votes may a candidate forget in a crash?</summary>Those that it received. It loses this election, and no harm is done. The one that it gave is the one it has to remember.</details>
   </details>

4. **Chance settles what no rule can** <!-- use randomized-election-timeouts -->

   If all timers ran out at the same moment, each machine would vote for itself, again and again. Waiting times that are drawn by chance let one of them be first in nearly all cases.

   <details><summary>Review questions</summary>
   <details><summary>Could the machine with the smallest number always begin?</summary>It may be the one that has crashed. A rule for that case needs to know who is alive, and that is what nobody can know for sure.</details>
   <p><strong>Common misconception</strong> “A timeout shows that the leader is dead.” It shows only that nothing has arrived. The leader may be slow, or the cable may be broken.</p>
   </details>
