import random

from _load import load_solution

mod = load_solution(__file__)
Leader, Entry, Append, Reply = mod.Leader, mod.Entry, mod.Append, mod.Reply
raft = load_solution("raft-append")
elections = load_solution("raft-vote")


def entries(text):
    return [Entry(int(word[0]), word[1:]) for word in text.split()]


def test_the_first_message_begins_after_the_log():
    leader = Leader(["b", "c"], 3, entries("1a 2b"))
    assert leader.message("b") == Append(3, 2, 2, [], 0)
    assert leader.add("c") == 3 and leader.add("d") == 4
    assert leader.message("b") == Append(3, 2, 2, entries("3c 3d"), 0)
    assert Leader(["b"], 1, []).message("b") == Append(1, 0, 0, [], 0)


def test_a_refusal_goes_to_the_front():
    leader = Leader(["b", "c"], 3, entries("1a 2b 2c"))
    leader.on_reply("b", Reply(3, False, 2))
    assert leader.message("b") == Append(3, 2, 2, entries("2c"), 0)
    leader.on_reply("b", Reply(3, False, 0))
    assert leader.message("b") == Append(3, 0, 0, entries("1a 2b 2c"), 0)
    assert leader.message("c").before == 3


def test_what_a_follower_has_is_not_sent_again():
    leader = Leader(["b", "c"], 3, entries("1a 2b"))
    leader.add("c")
    leader.add("d")
    leader.on_reply("b", Reply(3, True, 4))
    assert leader.message("b") == Append(3, 4, 3, [], 4)


def test_more_than_half_of_all_machines():
    for others in range(1, 7):
        names = [f"n{i}" for i in range(others)]
        leader = Leader(names, 1, [])
        leader.add("x")
        for i, name in enumerate(names, 2):
            leader.on_reply(name, Reply(1, True, 1))
            assert leader.commit == (1 if 2 * i > others + 1 else 0)


def test_the_guess_is_not_counted():
    leader = Leader(["b", "c"], 2, entries("1a 1b"))
    leader.add("c")
    leader.on_reply("b", Reply(2, False, 1))
    assert leader.commit == 0
    leader.on_reply("b", Reply(2, True, 3))
    assert leader.commit == 3 and leader.message("c").commit == 3


def test_an_entry_of_an_earlier_term_has_to_wait():
    leader = Leader(["b", "c"], 4, entries("1a 2b"))
    leader.on_reply("b", Reply(4, True, 2))
    leader.on_reply("c", Reply(4, True, 2))
    assert leader.commit == 0
    leader.add("new")
    assert leader.commit == 0
    leader.on_reply("c", Reply(4, True, 3))
    assert leader.commit == 3


def test_late_replies_do_no_harm():
    leader = Leader(["b", "c", "d", "e"], 1, [])
    for command in "vwxyz":
        leader.add(command)
    leader.on_reply("b", Reply(1, True, 5))
    leader.on_reply("b", Reply(1, True, 2))
    leader.on_reply("b", Reply(1, False, 1))
    assert leader.match["b"] == 5 and leader.message("b").before == 5
    leader.on_reply("c", Reply(1, True, 4))
    assert leader.commit == 4


def test_a_larger_term_ends_the_leadership():
    leader = Leader(["b", "c"], 2, [])
    leader.add("x")
    leader.on_reply("b", Reply(3, False, 0))
    assert leader.active is False
    leader.on_reply("c", Reply(2, True, 1))
    assert leader.commit == 0 and leader.active is False
    leader.add("y")
    assert leader.log == entries("2x")


def test_a_message_does_not_change_later():
    leader = Leader(["b", "c"], 2, [])
    leader.add("x")
    message = leader.message("b")
    leader.add("y")
    assert message.entries == entries("2x")


def test_nothing_confirmed_is_ever_lost():
    """Whole clusters with elections, failures and a bad network."""
    rng = random.Random(11)
    total = changes = 0
    for _ in range(80):
        names = "abcde"
        voters = {n: elections.Server(n, 5) for n in names}
        stores = {n: raft.Follower() for n in names}
        confirmed = []
        for _ in range(14):
            name = rng.choice(names)
            up = [n for n in names if n == name or rng.random() < 0.6]
            for n in names:
                voters[n].log = [entry.term for entry in stores[n].log]
            request = elections.stand(voters[name])
            for n in up:
                if n != name:
                    reply = elections.vote(voters[n], request)
                    stores[n].term = max(stores[n].term, voters[n].term)
                    elections.count(voters[name], n, reply)
            if voters[name].role != "leader":
                continue
            changes += 1
            term = voters[name].term
            leader = Leader([n for n in names if n != name], term, stores[name].log)
            assert leader.log[: len(confirmed)] == confirmed
            mail = []
            for _ in range(rng.randint(0, 25)):
                if rng.random() < 0.15:
                    leader.add(f"{term}.{len(leader.log)}")
                    stores[name].log, stores[name].term = list(leader.log), term
                n = rng.choice([n for n in names if n != name])
                if n in up:
                    mail.append((n, raft.append(stores[n], leader.message(n))))
                if mail and rng.random() < 0.8:
                    leader.on_reply(*mail.pop(rng.randrange(len(mail))))
            new = leader.log[: leader.commit]
            assert new[: len(confirmed)] == confirmed[: len(new)]
            confirmed = max(confirmed, new, key=len)
        total += len(confirmed)
    assert total > 80 and changes > 300
