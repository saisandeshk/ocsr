import base64
import hashlib
import hmac
import json

from _load import load_solution

mod = load_solution(__file__)
issue, read = mod.issue, mod.read

KEY, OLD = b"a key of the server", b"an older one"
GUEST = {"user": 7, "name": "Zoë", "groups": ["staff", "press"]}


def letters(raw):
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def by_hand(content, key):
    """A ticket with this content, made without the solution."""
    body = letters(content)
    return body + "." + letters(hmac.digest(key, body.encode(), hashlib.sha256))


def test_the_data_come_back_as_they_were():
    ticket = issue(GUEST, [KEY], now=100, lifetime=50)
    assert read(ticket, [KEY], now=100) == GUEST
    assert read(issue({}, [KEY], 0, 9), [KEY], 5) == {}


def test_a_ticket_has_the_agreed_form():
    content = json.dumps({"data": GUEST, "until": 150}).encode()
    assert issue(GUEST, [KEY, OLD], now=100, lifetime=50) == by_hand(content, KEY)


def test_the_time_ends_at_the_second():
    ticket = issue(GUEST, [KEY], now=100, lifetime=50)
    assert read(ticket, [KEY], now=149) == GUEST
    assert read(ticket, [KEY], now=150) is None and read(ticket, [KEY], 999) is None


def test_a_strange_key_signs_nothing():
    ticket = issue(GUEST, [b"guessed"], now=100, lifetime=50)
    assert read(ticket, [KEY, OLD], now=100) is None
    assert read(ticket, [], now=100) is None


def test_an_old_key_is_still_accepted():
    ticket = issue(GUEST, [OLD], now=100, lifetime=50)
    assert read(ticket, [KEY, OLD], now=100) == GUEST
    # And a new ticket is signed with the first one.
    assert read(issue(GUEST, [KEY, OLD], 100, 50), [KEY], 100) == GUEST
    assert read(issue(GUEST, [KEY, OLD], 100, 50), [OLD], 100) is None


def test_a_changed_body_is_found_out():
    ticket = issue(GUEST, [KEY], now=100, lifetime=50)
    other = json.dumps({"data": {"user": 1}, "until": 10**9}).encode()
    signature = ticket.split(".")[1]
    assert read(letters(other) + "." + signature, [KEY], now=100) is None
    assert read(by_hand(other, b""), [KEY], now=100) is None
    assert (
        read(letters(other) + "." + letters(hashlib.sha256(other).digest()), [KEY], 100)
        is None
    )


def test_every_single_letter_counts():
    ticket = issue({"user": 7}, [KEY], now=100, lifetime=50)
    for i, c in enumerate(ticket):
        changed = ticket[:i] + ("A" if c != "A" else "B") + ticket[i + 1 :]
        assert read(changed, [KEY], now=100) is None, i


def test_a_shorter_signature_is_none():
    ticket = issue(GUEST, [KEY], now=100, lifetime=50)
    body, signature = ticket.split(".")
    for n in range(len(signature)):
        assert read(f"{body}.{signature[:n]}", [KEY], now=100) is None


def test_nothing_can_be_added_to_a_good_ticket():
    ticket = issue(GUEST, [KEY], now=100, lifetime=50)
    body, signature = ticket.split(".")
    for more in ("=", "!", ".", " ", "\n", ".x", "é"):
        assert read(ticket + more, [KEY], now=100) is None
        assert read(more + ticket, [KEY], now=100) is None
        assert read(f"{body}.{signature[:5]}{more}{signature[5:]}", [KEY], 100) is None
        assert read(f"{body}{more}.{signature}", [KEY], now=100) is None


def test_garbage_is_refused_and_raises_nothing():
    for text in ("", ".", "..", "abc", "abc.", ".abc", "é.é", "a.b.c", "=.=", "\0.\0"):
        assert read(text, [KEY, OLD], now=100) is None
