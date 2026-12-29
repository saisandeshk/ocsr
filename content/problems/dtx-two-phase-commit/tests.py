import pytest

from _load import load_solution

mod = load_solution(__file__)
Shard, transact, recover = mod.Shard, mod.transact, mod.recover


class Crash(Exception):
    """The power is gone."""


class Paper(list):
    """A log on a disk. When the shared count of writes is used up, the power goes."""

    def __init__(self, left):
        super().__init__()
        self.left = left

    def append(self, entry):
        if self.left[0] == 0:
            raise Crash
        self.left[0] -= 1
        super().append(entry)


def bank():
    """Two machines with 100 on each account, and an empty log of the coordinator."""
    shards = {name: Shard([]) for name in ("north", "south")}
    log = []
    assert transact("start", {"north": {"a": 100}, "south": {"b": 100}}, shards, log)
    return shards, log


MOVE = {"north": {"a": 70}, "south": {"b": 130}}


def test_a_promise_changes_no_data_yet():
    shard = Shard([])
    assert shard.prepare("t1", {"x": 5}) is True
    assert shard.data == {} and shard.in_doubt() == ["t1"]
    assert shard.log == [("prepared", "t1", {"x": 5})]
    shard.finish("t1", True)
    assert shard.data == {"x": 5} and shard.in_doubt() == []
    assert shard.log[1:] == [("committed", "t1")]


def test_what_is_given_up_leaves_no_trace_in_the_data():
    shard = Shard([])
    shard.prepare("t1", {"x": 5})
    shard.finish("t1", False)
    assert shard.data == {} and shard.log[-1] == ("aborted", "t1")
    assert shard.prepare("t2", {"x": 6}) is True


def test_a_promised_key_is_refused_to_everybody_else():
    shard = Shard([])
    shard.prepare("t1", {"x": 5, "y": 6})
    assert shard.prepare("t2", {"y": 7, "z": 8}) is False
    assert shard.in_doubt() == ["t1"] and len(shard.log) == 1
    assert shard.prepare("t3", {"z": 8}) is True


def test_a_transfer_happens_on_both_machines():
    shards, log = bank()
    assert transact("t1", MOVE, shards, log) is True
    assert shards["north"].data == {"a": 70} and shards["south"].data == {"b": 130}
    assert log == [("commit", "start"), ("commit", "t1")]


def test_one_no_is_enough_to_stop_all():
    shards, log = bank()
    shards["south"].prepare("other", {"b": 0})
    assert transact("t1", MOVE, shards, log) is False
    assert shards["north"].data == {"a": 100} and shards["north"].in_doubt() == []
    assert shards["south"].in_doubt() == ["other"] and log == [("commit", "start")]


def test_an_end_that_is_told_twice_counts_once():
    shard = Shard([])
    shard.prepare("t1", {"x": 5})
    for _ in range(2):
        shard.finish("t1", True)
    shard.finish("never heard of", True)
    assert len(shard.log) == 2 and shard.data == {"x": 5}


def test_a_machine_comes_back_from_its_log():
    shard = Shard([])
    shard.prepare("t1", {"x": 1, "y": 1})
    shard.finish("t1", True)
    shard.prepare("t2", {"x": 2})
    shard.finish("t2", False)
    shard.prepare("t3", {"y": 3})
    before = list(shard.log)
    again = Shard(shard.log)
    assert again.data == {"x": 1, "y": 1} and again.in_doubt() == ["t3"]
    assert again.log == before
    # The promise still holds: nobody else gets the key.
    assert again.prepare("t4", {"y": 4}) is False
    again.finish("t3", True)
    assert again.data == {"x": 1, "y": 3}


def test_the_log_of_the_coordinator_ends_every_doubt():
    shards = {"north": Shard([]), "south": Shard([])}
    shards["north"].prepare("t1", {"a": 1})
    shards["south"].prepare("t1", {"b": 1})
    shards["south"].prepare("t2", {"c": 2})
    recover(shards, [("commit", "t1")])
    assert shards["north"].data == {"a": 1} and shards["south"].data == {"b": 1}
    assert all(s.in_doubt() == [] for s in shards.values())


def test_a_crash_at_any_moment_leaves_all_or_nothing():
    ends = []
    for crash_at in range(6):
        left = [10**6]
        logs = {name: Paper(left) for name in ("north", "south", "coordinator")}
        own = logs.pop("coordinator")
        shards = {name: Shard(log) for name, log in logs.items()}
        transact("start", {"north": {"a": 100}, "south": {"b": 100}}, shards, own)
        left[0] = crash_at
        if crash_at < 5:
            with pytest.raises(Crash):
                transact("t1", MOVE, shards, own)
        else:
            transact("t1", MOVE, shards, own)
        # Only the paper is left.
        left[0] = 10**6
        shards = {name: Shard(log) for name, log in logs.items()}
        recover(shards, own)
        data = shards["north"].data | shards["south"].data
        assert all(s.in_doubt() == [] for s in shards.values())
        ends.append((data["a"], data["b"]))
    # Two promises, and then the word of the coordinator decides.
    assert ends == [(100, 100)] * 3 + [(70, 130)] * 3


def test_what_is_passed_in_stays_as_it_was():
    shards, log = bank()
    work = {"north": {"a": 1}, "south": {"b": 2}}
    transact("t1", work, shards, log)
    assert work == {"north": {"a": 1}, "south": {"b": 2}}
    writes = {"q": 1}
    shards["north"].prepare("t2", writes)
    writes["q"] = 99
    shards["north"].finish("t2", True)
    assert shards["north"].data["q"] == 1
