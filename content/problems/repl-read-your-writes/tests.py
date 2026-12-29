import random

from _load import load_solution

mod = load_solution(__file__)
Session = mod.Session


class Copy:
    """The leader, or a follower whose position the test decides."""

    def __init__(self, changes, position=None):
        self.changes, self.fixed, self.reads = changes, position, 0

    @property
    def position(self):
        return len(self.changes) if self.fixed is None else self.fixed

    def write(self, key, value):
        assert self.fixed is None, "a follower takes no writes"
        self.changes.append((key, value))
        return len(self.changes)

    def read(self, key):
        self.reads += 1
        return dict(self.changes[: self.position]).get(key)


def world(*positions, changes=5):
    log = [("x", i) for i in range(1, changes + 1)]
    return Copy(log), [Copy(log, p) for p in positions]


def test_a_new_change_is_seen_at_once():
    leader, followers = world(5, 5)
    s = Session(leader, followers)
    s.write("x", "mine")
    assert s.token == 6 and s.read("x") == "mine" and leader.reads == 1
    followers[1].fixed = 6
    assert s.read("x") == "mine" and leader.reads == 1 and followers[1].reads == 1


def test_the_followers_take_turns():
    leader, followers = world(5, 5, 5)
    s = Session(leader, followers)
    for _ in range(7):
        assert s.read("x") == 5
    assert [f.reads for f in followers] == [3, 2, 2] and leader.reads == 0


def test_a_follower_that_is_behind_is_left_out():
    leader, followers = world(4, 3, 4, 2)
    s = Session(leader, followers, token=3)
    values = [s.read("x") for _ in range(4)]
    # The first one is at 4. From then on, only the first and the third are far enough.
    assert values == [4, 4, 4, 4] and [f.reads for f in followers] == [2, 0, 2, 0]


def test_exactly_far_enough():
    leader, followers = world(3)
    assert Session(leader, followers, token=3).read("x") == 3 and leader.reads == 0
    assert Session(leader, followers, token=4).read("x") == 5 and leader.reads == 1


def test_what_was_seen_does_not_disappear():
    leader, followers = world(5, 2)
    s = Session(leader, followers)
    assert [s.read("x") for _ in range(3)] == [5, 5, 5] and s.token == 5
    # The other way round, an old value may come before a new one.
    s = Session(leader, followers[::-1])
    assert [s.read("x") for _ in range(3)] == [2, 5, 5]


def test_the_leader_moves_the_token_but_not_the_turn():
    leader, followers = world(1, 1)
    s = Session(leader, followers, token=2)
    assert s.read("x") == 5 and s.token == 5
    for f in followers:
        f.fixed = 5
    s.read("x")
    assert [f.reads for f in followers] == [1, 0]


def test_without_followers_the_leader_answers():
    leader, _ = world()
    s = Session(leader, [])
    assert s.read("x") == 5 and s.read("nothing") is None


def test_the_token_goes_to_another_device():
    leader, followers = world(5)
    phone = Session(leader, followers)
    phone.write("x", "mine")
    assert Session(leader, followers, token=phone.token).read("x") == "mine"
    assert Session(leader, followers).read("x") == 5


def test_random_days_of_many_users():
    rng = random.Random(4)
    for _ in range(40):
        leader, followers = world(0, 0, 0, changes=0)
        users = [Session(leader, followers) for _ in range(4)]
        seen, number = [0] * 4, 0
        for _ in range(150):
            what, u = rng.random(), rng.randrange(4)
            if what < 0.2:
                number += 1
                users[u].write("x", number)
                seen[u] = number
            elif what < 0.5:
                f = rng.choice(followers)
                f.fixed = rng.randint(f.fixed, len(leader.changes))
            else:
                before = leader.reads
                could = any(f.fixed >= users[u].token for f in followers)
                value = users[u].read("x") or 0
                assert value >= seen[u]
                assert (leader.reads == before) == could
                seen[u] = value
