import random

from _load import load_solution

mod = load_solution(__file__)
relation, Member, Message = mod.relation, mod.Member, mod.Message


def group(n):
    names = [f"m{i}" for i in range(n)]
    return [Member(name, names) for name in names]


def texts(messages):
    return [m.text for m in messages]


def test_four_ways_in_which_two_clocks_can_stand():
    assert relation({"a": 1, "b": 0}, {"a": 1, "b": 2}) == "before"
    assert relation({"a": 3, "b": 2}, {"a": 1, "b": 2}) == "after"
    assert relation({"a": 3, "b": 2}, {"a": 1, "b": 4}) == "concurrent"
    assert relation({"a": 3, "b": 2}, {"b": 2, "a": 3}) == "same"


def test_a_missing_name_counts_as_zero():
    assert relation({"a": 1}, {"a": 1, "b": 0}) == "same"
    assert relation({"a": 1}, {"b": 1}) == "concurrent"
    assert relation({}, {"b": 1}) == "before"


def test_the_clock_of_a_message_stays_as_it_is():
    a, b = group(2)
    first, second = a.send("1"), a.send("2")
    assert first == Message("m0", {"m0": 1, "m1": 0}, "1")
    assert second.clock == {"m0": 2, "m1": 0}
    assert texts(b.receive(first)) == ["1"]
    assert b.send("3").clock == {"m0": 1, "m1": 1}
    assert first.clock == {"m0": 1, "m1": 0}


def test_messages_of_one_sender_stay_in_order():
    a, b = group(2)
    m = [a.send(str(i)) for i in range(4)]
    assert b.receive(m[2]) == [] and b.receive(m[1]) == []
    assert texts(b.receive(m[0])) == ["0", "1", "2"]
    assert texts(b.receive(m[3])) == ["3"]


def test_an_answer_waits_for_its_question():
    a, b, c = group(3)
    question = a.send("?")
    b.receive(question)
    answer = b.send("!")
    # It is the first message of b, and still too early.
    assert c.receive(answer) == []
    assert texts(c.receive(question)) == ["?", "!"]


def test_what_arrives_twice_is_shown_once():
    a, b = group(2)
    one, two = a.send("1"), a.send("2")
    assert b.receive(two) == [] and b.receive(two) == []
    assert texts(b.receive(one)) == ["1", "2"]
    assert b.receive(one) == [] and b.receive(two) == [] and a.receive(one) == []
    assert texts(b.receive(a.send("3"))) == ["3"]


def test_those_that_arrived_first_come_first():
    a, b, c, d, e = group(5)
    start = a.send("start")
    late = []
    for member in (b, c, d):
        member.receive(start)
        late.append(member.send(member.name))
    for message in (late[2], late[0], late[1]):
        assert e.receive(message) == []
    assert texts(e.receive(start)) == ["start", "m3", "m1", "m2"]


def test_random_chats_against_the_true_past():
    """Each message is known with the set of all messages that its sender had seen."""
    rng = random.Random(7)
    waited = 0
    for _ in range(40):
        members = group(4)
        seen = {m.name: [] for m in members}
        past, clocks, mail = {}, {}, []
        for step in range(120):
            if step < 60 and rng.random() < 0.5:
                sender = rng.choice(members)
                text = f"t{step}"
                message = sender.send(text)
                past[text], clocks[text] = set(seen[sender.name]), message.clock
                seen[sender.name].append(text)
                for other in members:
                    if other is not sender:
                        mail += [(other, message)] * rng.choice([1, 1, 2])
            elif mail:
                other, message = mail.pop(rng.randrange(len(mail)))
                shown = texts(other.receive(message))
                waited += not shown
                seen[other.name] += shown
        rng.shuffle(mail)
        for other, message in mail:
            seen[other.name] += texts(other.receive(message))
        for order in seen.values():
            assert sorted(order) == sorted(past)
            place = {text: i for i, text in enumerate(order)}
            for text, before in past.items():
                assert all(place[b] < place[text] for b in before)
        for x in past:
            for y in past:
                want = (
                    "before"
                    if x in past[y]
                    else "after"
                    if y in past[x]
                    else "concurrent"
                )
                assert relation(clocks[x], clocks[y]) == ("same" if x == y else want)
    assert waited > 100
