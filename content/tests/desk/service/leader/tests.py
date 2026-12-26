import importlib.util
import os
import random
import sys

import pytest


@pytest.fixture(scope="module")
def mine():
    """The reader's file, as a module."""
    spec = importlib.util.spec_from_file_location("leader", os.environ["SOURCE"])
    module = importlib.util.module_from_spec(spec)
    sys.modules["leader"] = module
    spec.loader.exec_module(module)
    return module


def fail(why):
    pytest.fail(why, pytrace=False)


class Group:
    """Some nodes, and the wires between them. No term may ever have two leaders."""

    def __init__(self, mine, size):
        self.mine, self.size = mine, size
        self.disks = [{} for _ in range(size)]
        self.nodes = [mine.Node(i, size, d) for i, d in enumerate(self.disks)]
        self.side, self.waiting, self.leaders = [0] * size, [], {}

    def __getitem__(self, i):
        return self.nodes[i]

    def look(self, i):
        node = self.nodes[i]
        if node.role == "leader" and self.leaders.setdefault(node.term, i) != i:
            fail(f"Nodes {self.leaders[node.term]} and {i} both lead in term {node.term}.")

    def timeout(self, i):
        self.waiting += self.nodes[i].timeout()
        self.look(i)

    def deliver(self, m):
        if self.side[m.sender] == self.side[m.to]:
            self.waiting += self.nodes[m.to].receive(m)
            self.look(m.to)

    def settle(self):
        """Carries messages until nobody sends any more."""
        for _ in range(5000):
            if not self.waiting:
                return
            self.deliver(self.waiting.pop(0))
        fail("The nodes never stop answering each other.")

    def crash(self, i):
        self.nodes[i] = self.mine.Node(i, self.size, self.disks[i])

    def roles(self):
        return " ".join(n.role for n in self.nodes)


@pytest.fixture
def group(mine):
    return lambda size: Group(mine, size)


@pytest.fixture
def node(mine):
    return lambda me=0, size=3, disk=None: mine.Node(me, size, {} if disk is None else disk)


@pytest.fixture
def vote(mine):
    """What a node answers to somebody who asks for its vote."""

    def ask(node, sender, term):
        said = node.receive(mine.Message("ask", sender, node.me, term))
        if len(said) != 1 or said[0].kind != "vote" or said[0].to != sender or said[0].sender != node.me:
            fail(f"Node {sender} has asked node {node.me} for its vote, and should get one 'vote' back. This came: {said}")
        return said[0]

    return ask


@pytest.fixture
def give(mine):
    """Gives a node a vote that somebody has granted, or refused."""
    return lambda node, sender, term, granted=True: node.receive(mine.Message("vote", sender, node.me, term, granted))


def check(node, role, term):
    if (node.role, node.term) != (role, term):
        fail(f"The node should be a {role} in term {term}, and is a {node.role} in term {node.term}.")


def to_all(messages, kind, term, sender, size):
    """Whether these are messages of this kind, one to each other node."""
    others = [i for i in range(size) if i != sender]
    if sorted(m.to for m in messages) != others:
        fail(f"Node {sender} should send one '{kind}' to each of the nodes {others}. It sends {messages}.")
    for m in messages:
        if (m.kind, m.term, m.sender) != (kind, term, sender):
            fail(f"This should be a '{kind}' of node {sender} in term {term}: {m}")


def test_a_node_begins_as_a_follower_in_term_0(node):
    check(node(), "follower", 0)


def test_when_its_timer_runs_out_it_asks_all_others(node):
    n = node(1, 4)
    to_all(n.timeout(), "ask", 1, 1, 4)
    check(n, "candidate", 1)


def test_more_than_half_of_all_make_a_leader(node, give):
    n = node(0, 5)
    n.timeout()
    assert not give(n, 3, 1), "with two of five votes it has nothing to say yet"
    check(n, "candidate", 1)
    to_all(give(n, 1, 1), "heartbeat", 1, 0, 5)
    check(n, "leader", 1)


def test_half_is_not_enough(node, give):
    n = node(0, 4)
    n.timeout()
    give(n, 1, 1)
    check(n, "candidate", 1)


def test_a_vote_that_comes_twice_counts_once(node, give):
    n = node(0, 5)
    n.timeout()
    for _ in range(4):
        give(n, 3, 1)
    check(n, "candidate", 1)
    give(n, 2, 1)
    check(n, "leader", 1)


def test_a_refused_vote_does_not_count(node, give):
    n = node()
    n.timeout()
    give(n, 1, 1, False)
    give(n, 2, 1, False)
    check(n, "candidate", 1)


def test_a_node_has_one_vote_in_each_term(node, vote):
    n = node(2, 3)
    assert vote(n, 0, 1).granted, "nobody has asked before, so node 0 gets the vote"
    assert not vote(n, 1, 1).granted, "the vote of term 1 is gone"
    assert vote(n, 0, 1).granted, "node 0 asks again, because the answer may have been lost, and gets the same one"
    assert vote(n, 1, 2).granted, "a new term has a new vote"
    check(n, "follower", 2)


def test_a_candidate_has_given_its_vote_to_itself(node, vote):
    n = node()
    n.timeout()
    assert not vote(n, 1, 1).granted, "a candidate cannot vote for another one in the same term"
    check(n, "candidate", 1)


def test_who_asks_in_an_old_term_learns_the_new_one(node, vote):
    n, late = node(0), node(2)
    vote(n, 1, 5)
    said = vote(n, 2, 3)
    assert not said.granted, "term 3 is over"
    assert said.term == 5, "the answer carries the term of the one who sends it"
    late.timeout()
    late.receive(said)
    check(late, "follower", 5)


def test_votes_of_an_earlier_election_do_not_count(node, give):
    n = node()
    n.timeout()
    n.timeout()
    check(n, "candidate", 2)
    give(n, 1, 1)
    check(n, "candidate", 2)
    give(n, 1, 2)
    check(n, "leader", 2)


def test_votes_it_had_in_an_earlier_election_are_gone(node, give):
    n = node(0, 5)
    n.timeout()
    give(n, 1, 1)
    n.timeout()
    give(n, 2, 2)
    check(n, "candidate", 2)


def test_a_candidate_follows_whoever_has_won_its_term(mine, node, vote):
    n = node(0, 5)
    n.timeout()
    said = n.receive(mine.Message("heartbeat", 3, 0, 1))
    check(n, "follower", 1)
    assert [(m.kind, m.to, m.term) for m in said] == [("seen", 3, 1)], "a heartbeat is answered with 'seen'"
    assert not vote(n, 4, 1).granted, "its vote of this term is gone all the same"


def test_a_heartbeat_of_an_old_term_leads_nobody(mine, node):
    n = node()
    n.timeout()
    n.timeout()
    said = n.receive(mine.Message("heartbeat", 1, 0, 1))
    check(n, "candidate", 2)
    assert [(m.kind, m.term) for m in said] == [("seen", 2)], "the answer tells the old leader of the newer term"


def test_a_leader_goes_on_with_heartbeats(group):
    g = group(3)
    g.timeout(2)
    g.settle()
    assert g.roles() == "follower follower leader"
    to_all(g[2].timeout(), "heartbeat", 1, 2, 3)
    check(g[2], "leader", 1)


def test_when_all_ask_at_once_a_later_term_decides(group):
    g = group(3)
    for i in range(3):
        g.timeout(i)
    g.settle()
    assert g.roles() == "candidate candidate candidate", "each has voted for itself"
    g.timeout(1)
    g.settle()
    assert g.roles() == "follower leader follower"


def test_two_of_five_elect_nobody(group):
    g = group(5)
    g.side = [0, 0, 1, 1, 1]
    for i in range(20):
        g.timeout(i % 2)
        g.settle()
        assert "leader" not in (g[0].role, g[1].role), "nodes 0 and 1 are cut off, and are not more than half of five"


def test_a_leader_that_was_cut_off_steps_down(group):
    g = group(5)
    g.timeout(0)
    g.settle()
    g.side = [0, 0, 1, 1, 1]
    g.timeout(3)
    g.settle()
    assert g.roles() == "leader follower follower leader follower", "one leads in term 1, and one in term 2"
    g.side = [0] * 5
    g.timeout(0)
    g.settle()
    assert g.roles() == "follower follower follower leader follower", "the answers to its heartbeats carry term 2"


def test_after_a_crash_it_knows_its_term_and_its_vote(node, vote):
    disk = {}
    vote(node(2, 3, disk), 0, 4)
    n = node(2, 3, disk)
    check(n, "follower", 4)
    assert not vote(n, 1, 4).granted, "before the crash it gave its vote of term 4 to node 0"
    assert vote(n, 0, 4).granted, "node 0 gets the same answer as before"
    assert vote(node(2, 3, disk), 1, 5).granted, "term 5 is new"


def test_after_a_crash_it_knows_that_it_voted_for_itself(node, vote):
    disk = {}
    node(0, 3, disk).timeout()
    n = node(0, 3, disk)
    check(n, "follower", 1)
    assert not vote(n, 1, 1).granted, "before the crash it was a candidate in term 1 and had its own vote"


def test_a_term_it_has_only_heard_of_outlives_a_crash_too(mine, node):
    disk = {}
    node(0, 3, disk).receive(mine.Message("heartbeat", 1, 0, 7))
    check(node(0, 3, disk), "follower", 7)


def test_no_term_ever_has_two_leaders(group):
    """Messages are lost, repeated and overtake each other, and nodes crash."""
    dice, terms = random.Random(5), 0
    for game in range(150):
        g = group(5 if game % 2 else 4)
        for _ in range(300):
            luck = dice.random()
            if luck < 0.03:
                g.crash(dice.randrange(g.size))
            elif luck < 0.12 or not g.waiting:
                g.timeout(dice.randrange(g.size))
            else:
                m = g.waiting[i := dice.randrange(len(g.waiting))]
                luck = dice.random()
                if luck > 0.1:
                    del g.waiting[i]  # otherwise it will come once more
                if luck < 0.9:
                    g.deliver(m)  # otherwise it is lost
                del g.waiting[60:]
        terms += len(g.leaders)
    assert terms > 100, "in all these games hardly anybody was elected"
