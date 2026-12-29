import copy
import random
from typing import NamedTuple

from _load import load_solution

mod = load_solution(__file__)
analysis, plan = mod.analysis, mod.plan


class Record(NamedTuple):
    kind: str
    tx: str | None = None
    page: int | None = None
    tables: tuple | None = None


def log_of(text, tables=({}, {})):
    """'B1 U1.7 C1 E1 [ ]': begin, update of page 7, commit, end, and a checkpoint."""
    kinds = {"B": "BEGIN", "U": "UPDATE", "R": "CLR", "C": "COMMIT", "E": "END"}
    log = []
    for word in text.split():
        if word in "[]":
            kind = "CHECKPOINT_BEGIN" if word == "[" else "CHECKPOINT_END"
            log.append(Record(kind, tables=tables if word == "]" else None))
        else:
            tx, _, page = word[1:].partition(".")
            log.append(Record(kinds[word[0]], tx, int(page) if page else None))
    return log


def test_the_last_record_of_each_transaction():
    log = log_of("[ ] B1 U1.7 B2 U2.8 U1.9")
    assert analysis(log, 1) == (
        {"1": ("running", 7), "2": ("running", 6)},
        {7: 4, 8: 6, 9: 7},
    )


def test_a_commit_is_not_the_end_yet():
    transactions, _ = analysis(log_of("[ ] B1 U1.7 C1 B2 U2.7"), 1)
    assert transactions == {"1": ("committed", 5), "2": ("running", 7)}
    assert analysis(log_of("[ ] B1 U1.7 C1 E1"), 1) == ({}, {7: 4})


def test_a_page_keeps_its_first_change():
    _, pages = analysis(log_of("[ ] B1 U1.7 U1.8 U1.7 R1.9 R1.8"), 1)
    assert pages == {7: 4, 8: 5, 9: 7}


def test_what_was_before_the_checkpoint_comes_from_its_tables():
    log = log_of(
        "B1 U1.7 B2 U2.8 [ ] U2.9", ({"1": ("running", 2), "2": ("running", 4)}, {7: 2})
    )
    assert analysis(log, 5) == (
        {"1": ("running", 2), "2": ("running", 7)},
        {7: 2, 9: 7},
    )


def test_a_transaction_that_ended_during_the_checkpoint():
    tables = ({"1": ("running", 2), "2": ("committed", 5)}, {})
    log = log_of("B1 U1.7 B2 U2.8 C2 [ C1 E1 ]", tables)
    assert analysis(log, 6)[0] == {"2": ("committed", 5)}


def test_a_record_during_the_checkpoint_is_newer_than_the_table():
    tables = ({"1": ("running", 2)}, {7: 2})
    log = log_of("B1 U1.7 [ U1.7 C1 ]", tables)
    assert analysis(log, 3) == ({"1": ("committed", 5)}, {7: 2})


def test_of_two_numbers_for_a_page_the_smaller_one_counts():
    # The table was made after the change at 4, and says 4. Or it is older, and says 2.
    for first in (2, 4):
        log = log_of("B1 U1.7 [ U1.7 ] U1.7", ({}, {7: first}))
        assert analysis(log, 3)[1] == {7: first}
    # Written and changed again within the checkpoint: the scan has seen 4.
    log = log_of("B1 U1.7 [ U1.7 U1.7 ]", ({}, {7: 5}))
    assert analysis(log, 3)[1] == {7: 4}


def test_a_second_checkpoint_without_an_end():
    log = log_of("[ ] B1 U1.7 [ U1.8", ({}, {5: 1}))
    assert analysis(log, 1) == ({"1": ("running", 6)}, {5: 1, 7: 4, 8: 6})


def test_the_plan_names_the_losers_and_the_beginning():
    transactions = {"c": ("running", 9), "a": ("running", 3), "b": ("committed", 12)}
    assert plan(transactions, {7: 4, 9: 2, 8: 11}) == (["a", "c"], 2)
    assert plan({}, {}) == ([], None) and plan({}, {3: 6}) == ([], 6)


def test_a_crash_after_any_record_of_a_random_history():
    rng = random.Random(0)
    for _ in range(60):
        log, open_, done, last, first = [], {}, set(), {}, {}
        checkpoint = saved = None
        for step in range(60):
            lsn, what = len(log) + 1, rng.random()
            if checkpoint is None and step == 20:
                log.append(Record("CHECKPOINT_BEGIN"))
                checkpoint = lsn
                when = rng.randint(21, 29)
            elif step == 30:
                log.append(Record("CHECKPOINT_END", tables=saved))
            elif what < 0.2 or not open_:
                tx = f"t{lsn}"
                log.append(Record("BEGIN", tx))
                open_[tx] = "running", lsn
            else:
                tx = rng.choice(sorted(open_))
                if open_[tx][0] == "committed":
                    log.append(Record("END", tx))
                    del open_[tx]
                elif what < 0.4:
                    log.append(Record("COMMIT", tx))
                    open_[tx] = "committed", lsn
                else:
                    page = rng.randrange(8)
                    log.append(Record(rng.choice(["UPDATE", "CLR"]), tx, page))
                    open_[tx] = "running", lsn
                    first.setdefault(page, lsn)
            if rng.random() < 0.2 and first:
                del first[rng.choice(sorted(first))]  # the page is written
            if checkpoint and step == when:
                saved = dict(open_), dict(first)
            if step >= 30:
                before = copy.deepcopy(log)
                transactions, pages = analysis(log, checkpoint)
                assert transactions == open_ and log == before
                # Every page that may lack a change is there, from early enough on.
                assert all(pages[p] <= lsn for p, lsn in first.items())
                assert all(log[lsn - 1].page == p for p, lsn in pages.items())
