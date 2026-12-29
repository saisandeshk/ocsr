import random

from _load import load_solution

mod = load_solution(__file__)
Version, take, is_visible, read = mod.Version, mod.take, mod.is_visible, mod.read


def test_what_is_noted_at_the_start():
    running = {9, 5, 7}
    snapshot = take(running, 12)
    running.add(11)
    assert (snapshot.low, snapshot.high, snapshot.running) == (
        5,
        12,
        frozenset({5, 7, 9}),
    )
    assert tuple(take(set(), 12)) == (12, 12, frozenset())


def test_a_creator_has_to_be_ended_and_committed():
    snapshot = take({5, 7}, 10)
    committed = {3, 5, 6, 10, 11}
    seen = [
        tx for tx in range(1, 13) if is_visible(Version("x", tx), snapshot, committed)
    ]
    # 5 committed after the snapshot, 10 and 11 began after it,
    # 4 and 8 were rolled back.
    assert seen == [3, 6]


def test_only_an_end_that_counts_hides_a_version():
    snapshot = take({5, 7}, 10)
    committed = {1, 3, 5, 6, 10, 11}
    hidden = [
        tx
        for tx in range(2, 13)
        if not is_visible(Version("x", 1, tx), snapshot, committed)
    ]
    assert hidden == [3, 6]


def test_one_sees_ones_own_changes_at_once():
    snapshot = take({5, 7}, 10)
    assert is_visible(Version("x", 7), snapshot, {1}, me=7)
    assert not is_visible(Version("x", 7), snapshot, {1}, me=5)
    assert not is_visible(Version("x", 1, 7), snapshot, {1}, me=7)
    assert is_visible(Version("x", 1, 7), snapshot, {1}, me=5)
    # Created and deleted again by oneself.
    assert not is_visible(Version("x", 7, 7), snapshot, {1}, me=7)
    # The number was given out after the snapshot.
    assert is_visible(Version("x", 12), snapshot, {1}, me=12)


def test_a_row_that_is_not_there_for_the_reader():
    snapshot = take({5}, 8)
    assert read([], snapshot, {1}) is None
    assert read([Version("a", 5), Version("b", 9)], snapshot, {1, 5, 9}) is None
    assert read([Version("a", 1, 3)], snapshot, {1, 3}) is None


def test_a_value_that_looks_like_nothing():
    assert read([Version(0, 1), Version(4, 9)], take(set(), 5), {1, 9}) == 0


def test_every_report_sees_the_world_of_its_first_moment():
    rng = random.Random(3)
    for _ in range(40):
        rows = {k: [Version(100, 0)] for k in "abcd"}
        truth = {k: 100 for k in "abcd"}
        committed, open_, reports, high = {0}, {}, [], 1
        for _ in range(150):
            what = rng.random()
            free = [k for k in rows if all(k not in c for c in open_.values())]
            if what < 0.3 and free:
                changes = {
                    k: rng.randrange(1000) for k in rng.sample(free, min(2, len(free)))
                }
                for key, value in changes.items():
                    last = max(
                        i
                        for i, v in enumerate(rows[key])
                        if v.xmin in committed and v.xmax not in committed
                    )
                    rows[key][last] = rows[key][last]._replace(xmax=high)
                    rows[key].append(Version(value, high))
                open_[high] = changes
                high += 1
            elif what < 0.7 and open_:
                tx = rng.choice(sorted(open_))
                changes = open_.pop(tx)
                if rng.random() < 0.6:
                    committed.add(tx)
                    truth |= changes
            else:
                snapshot = take(set(open_), high)
                reports.append((snapshot, dict(truth), None))
                for tx, changes in open_.items():
                    reports.append((snapshot, truth | changes, tx))
        for snapshot, world, me in reports:
            for key, versions in rows.items():
                # The number of one that was rolled back gets written over by the next
                # one, as in PostgreSQL. So only those that committed can look back.
                if me is None or me in committed:
                    seen = [
                        v for v in versions if is_visible(v, snapshot, committed, me)
                    ]
                    assert [v.value for v in seen] == [world[key]]
                    assert read(versions, snapshot, committed, me) == world[key]
