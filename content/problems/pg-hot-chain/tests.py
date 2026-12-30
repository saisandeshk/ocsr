import random

from _load import load_solution

mod = load_solution(__file__)
Page, Row, Redirect, FREE, DEAD = mod.Page, mod.Row, mod.Redirect, mod.FREE, mod.DEAD


def test_a_page_has_room_for_so_many_rows():
    page = Page(2)
    assert [page.insert(v, 1) for v in "xyz"] == [0, 1, None]
    assert page.slots == [Row("x", 1), Row("y", 1)]


def test_a_reader_sees_the_version_of_their_time():
    page = Page(9)
    root = page.insert("a", 3)
    assert page.update(root, "b", 5, 0) and page.update(root, "c", 8, 0)
    assert [page.read(root, t) for t in (2, 3, 4, 5, 7, 8, 99)] == [None, *"aabbcc"]
    page.delete(root, 10)
    assert [page.read(root, t) for t in (9, 10)] == ["c", None]
    assert page.slots == [Row("a", 3, 5, 1), Row("b", 5, 8, 2), Row("c", 8, 10)]


def test_a_version_can_end_at_time_zero():
    page = Page(9)
    root = page.insert("a", -1)
    page.update(root, "b", 0, -1)
    assert [page.read(root, t) for t in (-1, 0)] == ["a", "b"]
    page.prune(0)
    assert page.slots == [Redirect(1), Row("b", 0)]


def test_the_root_leads_to_the_first_version_that_stays():
    page = Page(9)
    root, other = page.insert("a", 1), page.insert("x", 1)
    for t, v in enumerate("bcd", 2):
        page.update(root, v, t, 0)
    page.prune(3)
    # The version b ended at 3. A reader at time 3 sees c.
    assert page.slots == [
        Redirect(3),
        Row("x", 1),
        FREE,
        Row("c", 3, 4, 4),
        Row("d", 4),
    ]
    page.prune(4)
    assert page.slots == [Redirect(4), Row("x", 1), FREE, FREE, Row("d", 4)]
    assert page.read(root, 4) == "d" and page.read(other, 4) == "x"


def test_nothing_happens_if_everything_is_needed():
    page = Page(9)
    root = page.insert("a", 1)
    page.update(root, "b", 5, 0)
    before = list(page.slots)
    page.prune(4)
    assert page.slots == before


def test_the_root_of_a_deleted_row_stays_taken():
    page = Page(3)
    root, other = page.insert("a", 1), page.insert("x", 1)
    page.update(root, "b", 2, 0)
    page.delete(root, 3)
    page.prune(3)
    assert page.slots == [DEAD, Row("x", 1), FREE] and page.read(root, 9) is None
    # The new row takes the free slot, and not the one an index may point at.
    assert page.insert("n", 4) == 2 and page.insert("m", 4) == 3
    page.prune(9)
    assert page.slots[root] == DEAD


def test_a_deleted_row_behind_a_redirect():
    page = Page(3)
    root = page.insert("a", 1)
    page.update(root, "b", 2, 0)
    page.prune(2)
    page.delete(root, 5)
    page.prune(5)
    assert page.slots == [DEAD, FREE]


def test_an_update_clears_the_page_only_when_it_is_full():
    page = Page(3)
    root = page.insert("a", 1)
    page.update(root, "b", 2, 2)
    page.update(root, "c", 3, 3)
    assert all(isinstance(s, Row) for s in page.slots)
    assert page.update(root, "d", 4, 3)
    assert page.slots == [Redirect(2), Row("d", 4), Row("c", 3, 4, 1)]


def test_an_old_reader_leaves_no_room():
    page = Page(3)
    root = page.insert("a", 1)
    page.update(root, "b", 2, 1)
    page.update(root, "c", 3, 1)
    before = list(page.slots)
    assert page.update(root, "d", 4, 1) is False
    assert page.slots == before and page.read(root, 1) == "a"
    assert page.update(root, "d", 4, 2) is True and page.read(root, 2) == "b"


def test_random_lives_against_a_full_history():
    rng = random.Random(1)
    for _ in range(60):
        page, history, alive, readers = Page(6), {}, set(), []
        for now in range(1, 120):
            what, oldest = rng.random(), min(readers, default=now)
            if what < 0.15:
                root = page.insert(now, now)
                assert (root is None) == (root not in range(1000))
                if root is not None:
                    assert root not in history
                    history[root] = [(now, now)]
                    alive.add(root)
            elif what < 0.65 and alive:
                root = rng.choice(sorted(alive))
                if page.update(root, now, now, oldest):
                    history[root].append((now, now))
            elif what < 0.72 and alive:
                root = rng.choice(sorted(alive))
                page.delete(root, now)
                history[root].append((now, None))
                alive.remove(root)
            elif what < 0.8:
                page.prune(oldest)
                rows = [s for s in page.slots if isinstance(s, Row)]
                assert all(r.until is None or r.until > oldest for r in rows)
            elif what < 0.9:
                readers.append(now)
            elif readers:
                readers.remove(rng.choice(readers))
            assert sum(isinstance(s, Row) for s in page.slots) <= 6
            for s in page.slots:
                assert not isinstance(s, Redirect) or isinstance(page.slots[s.to], Row)
            for t in [*readers, now]:
                for root, changes in history.items():
                    want = [v for since, v in changes if since <= t]
                    assert page.read(root, t) == (want[-1] if want else None)
