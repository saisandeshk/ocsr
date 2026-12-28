import random

from _load import load_solution

_module = load_solution(__file__)
truncate_at_stop = _module.truncate_at_stop
safe_emit_length = _module.safe_emit_length


def stream(pieces, stops):
    """What a server sends that uses both functions, piece by piece."""
    sent, buffer = [], ""
    for piece in pieces:
        buffer += piece
        text, hit = truncate_at_stop(buffer, stops)
        n = len(text) if hit else safe_emit_length(buffer, stops)
        sent.append(buffer[:n])
        buffer = buffer[n:]
        if hit:
            return sent, True
    return [*sent, buffer], False


def test_the_text_before_a_stop():
    assert truncate_at_stop("hello User: hi", ["User:"]) == ("hello ", True)


def test_a_text_without_a_stop_stays_whole():
    assert truncate_at_stop("hello", ["User:", "xyz"]) == ("hello", False)
    assert truncate_at_stop("hello", []) == ("hello", False)


def test_the_stop_that_begins_first_counts():
    assert truncate_at_stop("a END b STOP c", ["STOP", "END"]) == ("a ", True)
    assert truncate_at_stop("a END b STOP c", ["END", "STOP"]) == ("a ", True)


def test_a_text_that_begins_with_a_stop():
    assert truncate_at_stop("END of it", ["of", "END"]) == ("", True)


def test_an_empty_stop_is_ignored():
    assert truncate_at_stop("abc", [""]) == ("abc", False)
    assert safe_emit_length("abc", [""]) == 3
    assert safe_emit_length("abc", []) == 3


def test_the_beginning_of_a_stop_is_held_back():
    assert safe_emit_length("answer\n\nUs", ["\n\nUser:"]) == len("answer")
    assert safe_emit_length("answer\n", ["\n\nUser:"]) == len("answer")


def test_an_end_that_is_no_beginning_can_go():
    assert safe_emit_length("hello world", ["User:"]) == 11
    assert safe_emit_length("the User", ["User:"]) == 4
    assert safe_emit_length("the Users", ["User:"]) == 9
    assert safe_emit_length("", ["User:"]) == 0


def test_the_longest_end_is_held_back():
    assert safe_emit_length("xxab", ["abc", "bd"]) == 2
    assert safe_emit_length("xxab", ["bd", "abc"]) == 2
    assert safe_emit_length("aaa", ["aab"]) == 1


def test_a_buffer_shorter_than_the_stop():
    assert safe_emit_length("Us", ["User:"]) == 0


def test_a_stop_that_is_complete_is_not_held_back():
    assert safe_emit_length("abc", ["abc"]) == 3


def test_a_stream_sends_all_and_nothing_of_the_stop():
    rng = random.Random(4)
    for _ in range(400):
        text = "".join(rng.choice("ab.") for _ in range(rng.randrange(1, 14)))
        stops = [
            "".join(rng.choice("ab.") for _ in range(rng.randrange(1, 5)))
            for _ in range(rng.randrange(1, 3))
        ]
        cuts = sorted(rng.randrange(len(text) + 1) for _ in range(4))
        pieces = [text[a:b] for a, b in zip([0, *cuts], [*cuts, len(text)])]
        want = min((text.find(s) for s in stops if s in text), default=None)
        sent, hit = stream(pieces, stops)
        if want is None:
            assert not hit and "".join(sent) == text, (pieces, stops)
        else:
            assert hit, (pieces, stops)
            # A longer stop that began earlier may have been overtaken by a short
            # one that was complete first.
            assert text.startswith("".join(sent)) and len("".join(sent)) >= want, (
                pieces,
                stops,
            )
            assert not any(s in "".join(sent) for s in stops), (pieces, stops)
