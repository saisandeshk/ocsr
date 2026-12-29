import random

from _load import load_solution

mod = load_solution(__file__)
append, Entry, Follower = mod.append, mod.Entry, mod.Follower
Append, Reply = mod.Append, mod.Reply


def entries(text):
    return [Entry(int(word[0]), word[1:]) for word in text.split()]


def test_the_first_entries_of_an_empty_log():
    f = Follower()
    assert append(f, Append(1, 0, 0, entries("1a 1b"), 0)) == Reply(1, True, 2)
    assert f == Follower(1, entries("1a 1b"), 0)
    assert append(f, Append(1, 2, 1, [], 1)) == Reply(1, True, 2)
    assert f.commit == 1


def test_a_replaced_leader_is_refused():
    f = Follower(5, entries("1a"), 0)
    assert append(f, Append(4, 1, 1, entries("4b"), 2)) == Reply(5, False, 0)
    assert f == Follower(5, entries("1a"), 0)


def test_a_gap_is_refused_with_a_jump():
    f = Follower(2, entries("1a 1b"), 1)
    assert append(f, Append(3, 9, 2, entries("3x"), 9)) == Reply(3, False, 2)
    assert append(f, Append(3, 3, 2, entries("3x"), 9)) == Reply(3, False, 2)
    assert f == Follower(3, entries("1a 1b"), 1)


def test_a_wrong_term_before_is_refused_and_changes_nothing():
    f = Follower(2, entries("1a 2b 2c"), 1)
    assert append(f, Append(4, 3, 3, entries("4d"), 3)) == Reply(4, False, 2)
    assert f.log == entries("1a 2b 2c") and f.commit == 1


def test_wrong_entries_are_replaced_with_all_that_follow():
    f = Follower(2, entries("1a 2b 2c 2d 2e"), 1)
    assert append(f, Append(3, 1, 1, entries("2b 3x"), 3)) == Reply(3, True, 3)
    assert f.log == entries("1a 2b 3x") and f.commit == 3


def test_a_late_message_takes_nothing_away():
    f = Follower(3, entries("1a 2b 3c 3d"), 2)
    assert append(f, Append(3, 1, 1, entries("2b"), 1)) == Reply(3, True, 2)
    assert append(f, Append(3, 0, 0, [], 0)) == Reply(3, True, 0)
    assert f == Follower(3, entries("1a 2b 3c 3d"), 2)


def test_what_the_message_does_not_show_is_not_confirmed():
    # The leader has other entries at 2 and 3, and all are confirmed there.
    f = Follower(2, entries("1a 2x 2y"), 0)
    assert append(f, Append(4, 1, 1, [], 3)) == Reply(4, True, 1)
    assert f.commit == 1 and f.log == entries("1a 2x 2y")


def test_the_message_is_not_changed():
    f, new = Follower(1, entries("1a"), 0), entries("1b 1c")
    message = Append(1, 1, 1, new, 0)
    append(f, message)
    append(f, Append(1, 3, 1, entries("1d"), 0))
    append(f, Append(2, 0, 0, entries("2z"), 0))
    assert new == entries("1b 1c") and f.log == entries("2z")


def test_equal_entries_mean_equal_logs_in_random_histories():
    rng = random.Random(9)
    refused = replaced = 0
    for _ in range(150):
        followers = [Follower() for _ in range(3)]
        mail = []
        for term in range(1, 6):
            # Someone leads, with what they have, and sends pieces of the log around.
            log = list(rng.choice(followers).log)
            log += [Entry(term, f"{term}.{i}") for i in range(rng.randint(0, 3))]
            for _ in range(5):
                start = rng.randint(0, len(log))
                end = rng.randint(start, len(log))
                before_term = log[start - 1].term if start else 0
                message = Append(term, start, before_term, log[start:end], 0)
                mail += [(f, message) for f in followers]
            rng.shuffle(mail)
            for _ in range(rng.randint(5, len(mail))):
                f, message = mail.pop()
                before = list(f.log)
                reply = append(f, message)
                refused += not reply.ok and message.term == f.term
                if reply.ok:
                    end = message.before + len(message.entries)
                    assert f.log[message.before : end] == message.entries
                    if f.log[: len(before)] != before:
                        replaced += 1
                    else:
                        assert len(f.log) >= len(before)
            for a in followers:
                for b in followers:
                    same = [
                        i
                        for i, (x, y) in enumerate(zip(a.log, b.log))
                        if x.term == y.term
                    ]
                    if same:
                        assert a.log[: same[-1] + 1] == b.log[: same[-1] + 1]
    assert refused > 100 and replaced > 50
