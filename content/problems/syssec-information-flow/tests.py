import copy
import random

from _load import load_solution

Monitor = load_solution(__file__).Monitor

LABELS = {
    "board": set(),
    "pay": {"pay"},
    "plan": {"plan"},
    "both": {"pay", "plan"},
}
ALL = {"pay", "plan"}


def monitor(**clearance):
    return Monitor(copy.deepcopy(LABELS), clearance)


def test_a_process_reads_only_what_it_may_learn():
    m = monitor(p={"pay"})
    assert m.read("p", "board") is True and m.read("p", "pay") is True
    assert m.read("p", "plan") is False and m.read("p", "both") is False


def test_who_knows_nothing_may_write_everywhere():
    m = monitor(p=ALL)
    assert all(m.write("p", f) is True for f in LABELS)


def test_after_a_secret_the_public_place_is_closed():
    m = monitor(p=ALL)
    assert m.read("p", "pay") and m.write("p", "board") is False
    assert m.write("p", "pay") and m.write("p", "both") and not m.write("p", "plan")


def test_what_was_learned_adds_up():
    m = monitor(p=ALL)
    assert m.read("p", "pay") and m.read("p", "plan")
    assert [f for f in LABELS if m.write("p", f)] == ["both"]
    # Reading something public takes nothing away.
    assert m.read("p", "board") and not m.write("p", "board")


def test_a_refused_step_leaves_no_trace():
    m = monitor(p={"pay"}, q=ALL, r=set())
    assert not m.read("p", "both") and m.write("p", "board")
    assert m.read("q", "both") and not m.send("q", "p") and not m.send("q", "r")
    assert m.write("p", "board") and m.write("r", "board")


def test_to_be_allowed_to_learn_is_not_to_know():
    m = monitor(p=ALL, q=set())
    assert m.send("p", "q") is True and m.write("q", "board")
    assert m.write("p", "board")


def test_a_message_carries_all_that_the_sender_knows():
    m = monitor(p=ALL, q=ALL, r=ALL)
    assert m.read("p", "pay") and m.read("q", "plan")
    assert m.send("p", "q") is True and m.send("q", "r") is True
    assert [f for f in LABELS if m.write("r", f)] == ["both"]
    # The sender has learned nothing.
    assert m.write("p", "pay") and not m.write("q", "pay")


def test_one_process_does_not_share_its_memory_with_another():
    m = monitor(p=ALL, q=ALL)
    assert m.send("p", "q") and m.read("q", "pay")
    assert m.write("p", "board") and not m.write("q", "board")
    assert m.send("q", "p") and m.read("q", "plan")
    assert m.write("p", "pay") and not m.write("q", "pay")


def test_the_sets_that_were_passed_in_stay():
    labels, clearance = copy.deepcopy(LABELS), {"p": {"pay", "plan"}, "q": {"pay"}}
    m = Monitor(labels, clearance)
    for f in ("board", "pay", "both"):
        m.read("p", f)
        m.write("p", f)
    m.read("q", "pay")
    m.send("q", "p")
    assert labels == LABELS and clearance == {"p": {"pay", "plan"}, "q": {"pay"}}
    # Public is still public, whoever has read it before.
    assert m.read("q", "board") and Monitor(labels, {"z": set()}).read("z", "board")


def test_no_detour_is_found_in_ten_thousand_steps():
    # Follows the contents themselves: from which files does each one come?
    rng = random.Random(0)
    names, words = "pqrst", ["a", "b", "c"]
    for _ in range(100):
        some = lambda: {w for w in words if rng.random() < 0.5}
        labels = {f"f{i}": some() for i in range(5)}
        clearance = {p: some() for p in names}
        m = Monitor(labels, clearance)
        holds = {f: {f} for f in labels}
        knows = {p: set() for p in names}
        for _ in range(100):
            p, q, f = rng.choice(names), rng.choice(names), rng.choice(list(labels))
            step = rng.randrange(3)
            if step == 0 and m.read(p, f):
                knows[p] |= holds[f]
            if step == 1 and m.write(p, f):
                holds[f] |= knows[p]
            if step == 2 and m.send(p, q):
                knows[q] |= knows[p]
        assert all(labels[g] <= labels[f] for f in holds for g in holds[f])
        assert all(labels[g] <= clearance[p] for p in names for g in knows[p])
