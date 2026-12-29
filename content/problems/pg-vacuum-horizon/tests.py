import random

from _load import load_solution

mod = load_solution(__file__)
Version, Snapshot = mod.Version, mod.Snapshot
horizon, keep_by_horizon, keep_exact = mod.horizon, mod.keep_by_horizon, mod.keep_exact


def snap(high, *running):
    return Snapshot(min(running, default=high), high, frozenset(running))


def test_the_horizon_is_the_oldest_low():
    assert horizon([snap(20, 15, 9), snap(12), snap(30)], 40) == 9
    assert horizon([], 40) == 40


def test_without_readers_only_the_current_version_stays():
    versions = [Version("a", 1, 4), Version("b", 4, 6), Version("c", 6)]
    assert keep_by_horizon(versions, [], set(), {1, 4, 6}, 9) == versions[2:]
    assert keep_exact(versions, [], set(), {1, 4, 6}) == versions[2:]


def test_what_was_rolled_back_goes_at_once():
    # 5 was rolled back. It created one version and wanted to end another.
    versions = [Version("a", 1, 5), Version("b", 5)]
    readers = [snap(3)]
    assert keep_by_horizon(versions, readers, set(), {1}, 9) == versions[:1]
    assert keep_exact(versions, readers, set(), {1}) == versions[:1]


def test_what_is_still_going_on_stays():
    versions = [Version("a", 1, 5), Version("b", 5), Version("c", 5, 5)]
    assert keep_by_horizon(versions, [], {5}, {1}, 9) == versions
    assert keep_exact(versions, [], {5}, {1}) == versions


def test_the_end_has_to_be_below_the_horizon():
    versions = [Version("a", 1, 7), Version("b", 1, 8), Version("c", 1, 9)]
    committed = {1, 7, 8, 9}
    kept = keep_by_horizon(versions, [snap(8)], set(), committed, 12)
    assert kept == versions[1:]


def test_a_gap_between_two_readers():
    versions = [Version(i, i, i + 1) for i in range(1, 9)]
    committed = set(range(1, 10))
    readers = [snap(3), snap(7)]
    assert len(keep_by_horizon(versions, readers, set(), committed, 10)) == 7
    # A snapshot at 3 sees what 2 has written, one at 7 what 6 has written.
    assert [v.value for v in keep_exact(versions, readers, set(), committed)] == [2, 6]


def test_a_transaction_that_was_running_for_the_reader():
    # 4 was running at the snapshot and has committed since then.
    versions = [Version("a", 1, 4), Version("b", 4, 6), Version("c", 6)]
    readers, committed = [snap(6, 4)], {1, 4, 6}
    assert keep_exact(versions, readers, set(), committed) == [versions[0], versions[2]]
    assert keep_by_horizon(versions, readers, set(), committed, 9) == versions


def sees(version, snapshot, committed):
    """The rule for a reader, written in another way."""
    past = {t for t in committed if t < snapshot.high} - snapshot.running
    return version.xmin in past and version.xmax not in past


def test_random_tables_against_the_rule_itself():
    rng = random.Random(5)
    differs = 0
    for _ in range(400):
        n = 24
        running = set(rng.sample(range(n), 3))
        committed = {t for t in range(n) if t not in running and rng.random() < 0.8}
        versions = []
        for value in range(12):
            a = rng.randrange(n)
            b = rng.choice([None, rng.randint(a, n - 1)])
            versions.append(Version(value, a, b))
        readers = []
        for _ in range(rng.randrange(4)):
            high = rng.randint(1, n)
            was = {t for t in running if t < high}
            was |= set(rng.sample(range(high), min(high, 2)))
            readers.append(snap(high, *was))
        copy = list(versions)
        careful = keep_by_horizon(versions, readers, running, committed, n)
        exact = keep_exact(versions, readers, running, committed)
        assert versions == copy
        assert [v for v in versions if v in exact] == exact
        # Whoever reads now or later finds everything that they could see before.
        future = Snapshot(min(running), n, frozenset(running))
        for reader in [*readers, future]:
            seen = [v for v in versions if sees(v, reader, committed)]
            assert all(v in exact and v in careful for v in seen)
        for v in versions:
            over = v.xmax in committed and v.xmin in committed
            if over:
                assert (v in exact) == any(sees(v, r, committed) for r in readers)
            else:
                assert (v in exact) == (v.xmin in committed | running)
        assert set(exact) <= set(careful)
        differs += len(careful) > len(exact)
    assert differs > 50
