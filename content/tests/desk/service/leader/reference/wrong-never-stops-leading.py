"""Five machines agree on a leader, and nobody is above them who could decide.

Node is one of the machines. The rest is a small world for it to live in, with a clock and a network
of its own. Start it, and give it another number for another course of events: python3 leader.py 7
"""

import heapq
import random
import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class Message:
    kind: str  # "ask" for a vote, "vote", "heartbeat" of a leader, or "seen", the answer to that
    sender: int
    to: int
    term: int  # the term of the sender
    granted: bool = False  # only in a "vote": yes or no


class Node:
    """One of the machines 0 to size - 1."""

    def __init__(self, me, size, disk):
        """disk is a dictionary. What stands in it is still there when the machine comes back after a
        crash, and everything else is gone. The first time it is empty."""
        self.me, self.size, self.disk = me, size, disk
        self.role = "follower"  # or "candidate", or "leader"
        self.votes = set()  # who has voted for this one, in this term
        if not disk:
            self.enter(0, None)

    @property
    def term(self):
        return self.disk["term"]

    def enter(self, term, vote):
        """Begins a term, and stores both before anybody is told."""
        self.disk.update(term=term, vote=vote)

    def timeout(self):
        """Its timer has run out. Returns the messages that it sends now."""
        if self.role == "leader":
            return self.to_all("heartbeat")
        self.enter(self.term + 1, self.me)
        self.role, self.votes = "candidate", {self.me}
        return self.to_all("ask")

    def receive(self, message):
        """A message has arrived. Returns the messages that it sends now."""
        sender = message.sender
        if message.term > self.term:
            self.enter(message.term, None)
            if self.role != "leader":
                self.role = "follower"
        now = message.term == self.term
        if message.kind == "ask":
            granted = now and self.disk["vote"] in (None, sender)
            if granted:
                self.disk["vote"] = sender
            return [Message("vote", self.me, sender, self.term, granted)]
        if message.kind == "heartbeat":
            if now:
                self.role = "follower"
            return [Message("seen", self.me, sender, self.term)]
        if message.kind == "vote" and now and message.granted and self.role == "candidate":
            self.votes.add(sender)
            if len(self.votes) > self.size / 2:
                self.role = "leader"
                return self.to_all("heartbeat")
        return []

    def to_all(self, kind):
        return [Message(kind, self.me, i, self.term) for i in range(self.size) if i != self.me]


def world(dice, size=5):
    """Lets the machines run for six seconds, and says what happens."""
    disks = [{} for _ in range(size)]
    nodes = [Node(i, size, disks[i]) for i in range(size)]
    side = [0] * size  # messages pass only between machines on the same side. None is without power.
    alarm = [0] * size  # the number of the last alarm that each has set. Older ones do not count.
    later, count = [], 0  # what is going to happen, the earliest first
    begins = [(1, "power off"), (2, "power on"), (3, "split"), (5, "whole again")]
    lost = 0

    def at(when, *what):
        nonlocal count
        count += 1
        heapq.heappush(later, (when, count, what))

    def set_alarm(i, now):
        alarm[i] += 1
        wait = 0.05 if nodes[i].role == "leader" else dice.uniform(0.15, 0.3)
        at(now + wait, "alarm", i, alarm[i])

    def look(i, before, now):
        role, term = nodes[i].role, nodes[i].term
        if (role, term) == before or role == "follower" and before[0] != "leader":
            return
        does = {"candidate": "asks for votes", "leader": "leads", "follower": "gives up leading"}[role]
        print(f"{now:.3f} s  node {i} {does} in term {term}")

    for i in range(size):
        set_alarm(i, 0)
    for when, what in begins:
        at(when, what)
    while later:
        now, _, (what, *more) = heapq.heappop(later)
        if now > 6:
            break
        if what == "power off":
            lost = next((i for i in range(size) if nodes[i].role == "leader"), 0)
            side[lost] = None
            print(f"{now:.3f} s  node {lost} loses its power")
        elif what == "power on":
            nodes[lost], side[lost] = Node(lost, size, disks[lost]), 0
            set_alarm(lost, now)
            print(f"{now:.3f} s  node {lost} is back, and knows what is on its disk")
        elif what == "split":
            first = next((i for i in range(size) if nodes[i].role == "leader"), 0)
            few = sorted({first, (first + 1) % size})
            side[:] = [int(i in few) for i in range(size)]
            print(f"{now:.3f} s  a cable breaks: nodes {few[0]} and {few[1]} hear only each other")
        elif what == "whole again":
            side[:] = [0] * size
            print(f"{now:.3f} s  the cable is mended")
        else:
            i = more[0] if what == "alarm" else more[0].to
            if side[i] is None or what == "alarm" and more[1] != alarm[i]:
                continue
            if what == "message" and side[more[0].sender] != side[i]:
                continue
            node = nodes[i]
            before = node.role, node.term
            sends = node.timeout() if what == "alarm" else node.receive(more[0])
            for m in sends:
                at(now + dice.uniform(0.001, 0.01), "message", m)
            look(i, before, now)
            # Whoever hears from the leader, gives its vote away or takes a new part waits anew.
            heard = what == "message" and more[0].kind == "heartbeat" and more[0].term == node.term
            voted = any(m.kind == "vote" and m.granted for m in sends)
            if what == "alarm" or heard or voted or node.role != before[0]:
                set_alarm(i, now)
    leaders = [i for i in range(size) if nodes[i].role == "leader"]
    print("In the end", f"node {leaders[0]} leads." if len(leaders) == 1 else f"{len(leaders)} lead.")


if __name__ == "__main__":
    world(random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 1))
