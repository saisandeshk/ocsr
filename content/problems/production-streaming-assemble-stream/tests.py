import random

from _load import load_solution

Stream = load_solution(__file__).Stream


def read(raw, cuts=()):
    s, out, last = Stream(), [], 0
    for cut in [*cuts, len(raw)]:
        out += s.feed(raw[last:cut])
        last = cut
    return out, s.done


def test_two_events_in_one_piece():
    assert read(b"data: one\n\ndata: two\n\n") == (["one", "two"], False)


def test_an_event_waits_for_its_empty_line():
    s = Stream()
    assert (
        s.feed(b"data: on") == []
        and s.feed(b"e\n") == []
        and s.feed(b"\ndata: t") == ["one"]
        and s.feed(b"") == []
    )


def test_a_letter_that_is_cut_is_put_together():
    raw = "data: né 😀\n\n".encode()
    for cut in range(len(raw)):
        assert read(raw, [cut]) == (["né 😀"], False)


def test_several_lines_are_one_text():
    assert read(b"data: a\ndata:b\ndata:   c\n\n") == (["a\nb\n  c"], False)
    assert read(b"data:\ndata: x\n\n") == (["\nx"], False)


def test_other_lines_do_not_count():
    assert read(b": ping\n\nevent: word\ndata: hi\nid: 7\n\nretry: 5\n\n") == (
        ["hi"],
        False,
    )


def test_the_end_is_noticed_and_nothing_comes_after_it():
    s = Stream()
    assert s.feed(b"data: x\n\ndata: [DONE]\n\ndata: late\n\n") == ["x"] and s.done
    assert s.feed(b"data: later\n\n") == [] and s.done


def test_an_empty_text_is_an_event_too():
    assert read(b"data:\n\ndata: \n\n") == (["", ""], False)


def test_any_cuts_give_the_same():
    raw = "data: Zoë\ndata: 🙂🙂\n\n: x\n\ndata: ok\n\ndata: [DONE]\n\n".encode()
    rng = random.Random(0)
    for _ in range(200):
        cuts = sorted(rng.sample(range(len(raw)), rng.randint(0, 12)))
        assert read(raw, cuts) == (["Zoë\n🙂🙂", "ok"], True)
