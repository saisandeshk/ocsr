import hashlib

from _load import load_solution

mod = load_solution(__file__)
Ring = mod.Ring

SIZE = 2**64
KEYS = [f"user:{i}" for i in range(2_000)]


def position(text):
    return int.from_bytes(hashlib.md5(text.encode()).digest()[:8], "big")


def by_hand(servers, places, key, copies):
    """The same answer, slowly: all places in the order in which they follow the key."""
    at = position(key)
    circle = sorted(
        ((position(f"{s}#{i}") - at) % SIZE, s) for s in servers for i in range(places)
    )
    return list(dict.fromkeys(s for _, s in circle))[:copies]


def ring_of(servers, places=100):
    ring = Ring(places)
    for s in servers:
        ring.add(s)
    return ring


def test_an_empty_circle_has_no_owner():
    assert Ring().owners("user:1", 1) == [] and Ring(3).owners("user:1", 5) == []


def test_a_single_server_owns_every_key():
    ring = ring_of(["north"], places=2)
    assert all(ring.owners(k, 1) == ["north"] for k in KEYS[:50])


def test_a_key_belongs_to_the_server_that_follows():
    servers = ["north", "south", "east"]
    ring = ring_of(servers, places=4)
    assert [ring.owners(k, 1) for k in KEYS] == [
        by_hand(servers, 4, k, 1) for k in KEYS
    ]


def test_behind_the_last_place_comes_the_first_one():
    servers = ["north", "south"]
    last = max(position(f"{s}#0") for s in servers)
    behind = [k for k in KEYS if position(k) > last]
    first = min(servers, key=lambda s: position(f"{s}#0"))
    assert behind and all(
        ring_of(servers, places=1).owners(k, 1) == [first] for k in behind
    )


def test_a_place_at_the_position_of_the_key_counts():
    # The key is the text from which the server's own place was made.
    ring = ring_of(["north", "south", "east", "west"], places=3)
    assert ring.owners("east#1", 1) == ["east"] and ring.owners("south#2", 1) == [
        "south"
    ]


def test_the_copies_are_on_different_servers_in_their_order():
    servers = ["north", "south", "east", "west"]
    ring = ring_of(servers, places=20)
    for k in KEYS[:300]:
        assert ring.owners(k, 3) == by_hand(servers, 20, k, 3)
        assert len(set(ring.owners(k, 3))) == 3


def test_fewer_servers_than_copies_gives_all_of_them():
    ring = ring_of(["north", "south"], places=10)
    assert sorted(ring.owners("user:1", 5)) == ["north", "south"]
    # With one place for each, every single one of them has to be looked at.
    servers = ["north", "south", "east"]
    ring = ring_of(servers, places=1)
    assert all(ring.owners(k, 3) == by_hand(servers, 1, k, 3) for k in KEYS[:9])


def test_a_new_server_takes_keys_and_no_other_key_moves():
    ring = ring_of(["north", "south", "east", "west"])
    before = {k: ring.owners(k, 1)[0] for k in KEYS}
    ring.add("center")
    after = {k: ring.owners(k, 1)[0] for k in KEYS}
    moved = [k for k in KEYS if after[k] != before[k]]
    assert {after[k] for k in moved} == {"center"} and 0.1 * len(KEYS) < len(
        moved
    ) < 0.3 * len(KEYS)


def test_the_second_copy_becomes_the_first_when_a_server_goes():
    ring = ring_of(["north", "south", "east", "west"])
    before = {k: ring.owners(k, 2) for k in KEYS}
    ring.remove("south")
    for k, (first, second) in before.items():
        assert ring.owners(k, 1) == [second if first == "south" else first]


def test_the_keys_of_a_lost_server_go_to_several_others():
    ring = ring_of(["north", "south", "east", "west"])
    lost = [k for k in KEYS if ring.owners(k, 1) == ["south"]]
    ring.remove("south")
    assert {ring.owners(k, 1)[0] for k in lost} == {"north", "east", "west"}


def test_the_order_of_adding_makes_no_difference():
    a, b = ring_of(["north", "south", "east"]), ring_of(["east", "north", "south"])
    assert all(a.owners(k, 2) == b.owners(k, 2) for k in KEYS[:300])


def test_adding_twice_and_removing_a_stranger_change_nothing():
    ring, same = (
        ring_of(["north", "south"], places=5),
        ring_of(["north", "south"], places=5),
    )
    ring.add("north")
    ring.remove("nobody")
    assert all(ring.owners(k, 1) == same.owners(k, 1) for k in KEYS[:300])
    # And once is enough to take it off again.
    ring.remove("north")
    assert all(ring.owners(k, 2) == ["south"] for k in KEYS[:300])


def test_a_hundred_places_give_fair_shares():
    ring = ring_of([f"server-{i}" for i in range(5)])
    owned = [ring.owners(k, 1)[0] for k in KEYS]
    assert all(0.12 < owned.count(f"server-{i}") / len(KEYS) < 0.28 for i in range(5))


def test_many_keys_on_a_circle_with_thirty_thousand_places():
    ring = ring_of([f"server-{i}" for i in range(300)])
    assert all(len(ring.owners(f"key:{i}", 2)) == 2 for i in range(50_000))
