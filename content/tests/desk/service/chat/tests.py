import contextlib
import time

import pytest
import serving
from serving import Program, connect, fail, free_port


@pytest.fixture
def port():
    port = free_port()
    with Program(port) as p:
        p.opens(port)
        yield port
        if not p.is_running():
            fail(f"Your program has ended with status {p.p.returncode}. It should go on, whatever people do.")


class Person:
    """Somebody with a connection to the room."""

    def __init__(self, port, name=None, room=None):
        self.line, self.name, self.rest = connect(port, room=room), name, b""
        if name:
            self.says(name)

    def says(self, *lines):
        self.line.send("".join(f"{x}\n" for x in lines).encode())

    def next(self, instead):
        """The next line that comes. If there is none, the test fails with what should have come."""
        while b"\n" not in self.rest:
            piece = self.line.some(why=f"{self.name} should have got {instead}, and got nothing.")
            if not piece:
                fail(f"{self.name} should have got {instead}, but your program has ended the connection.")
            self.rest += piece
        line, _, self.rest = self.rest.partition(b"\n")
        return line.decode(errors="replace")

    def hears(self, *lines):
        for want in lines:
            if (got := self.next(repr(want))) != want:
                fail(f"{self.name} should have got {want!r}, and got {got!r}.")

    def hears_nothing(self, why):
        if self.rest or not self.line.is_silent(0.15):
            fail(f"{why}, but got {self.next('nothing')!r}.")

    def leaves(self):
        self.line.s.close()


def company(port, *names):
    """These people, one after the other. Each has heard of all who came later."""
    people = []
    for name in names:
        new = Person(port, name)
        for p in people:
            p.hears(f"* {name} is here")
        if not people:
            # Nobody is there to hear of the first one, so somebody has to look whether they are in.
            look_in(port, new)
        people.append(new)
    return people


def look_in(port, person):
    """Waits until the first one is in the room, and the news of it is out: whoever comes in before that may still hear it."""
    end, guests = time.monotonic() + serving.patience, []
    while True:
        guests.append(Person(port, f"guest {len(guests) + 1}"))
        last = guests[-1]
        if person.rest or not person.line.is_silent(0.2):
            break
        if time.monotonic() > end:
            serving.give_up(f"{person.name} is in the room, and a second person comes in. {person.name} should have got '* {last.name} is here', and got nothing.")
    while (got := person.next(f"'* {last.name} is here'")) != f"* {last.name} is here":
        if not got.startswith("* guest "):
            fail(f"{person.name} should have got '* {last.name} is here', and got {got!r}.")
    # Their first line comes after the news.
    person.says("one moment")
    while (got := last.next(f"'{person.name}: one moment'")) != f"{person.name}: one moment":
        if got != f"* {person.name} is here" and not got.startswith("* guest "):
            fail(f"{last.name} should have got '{person.name}: one moment', and got {got!r}.")
    for guest in guests:
        guest.leaves()
    leave = {f"* {guest.name} has left" for guest in guests}
    while leave:
        got = person.next(repr(min(leave)))
        # That nobody should get their own lines back is said by another test.
        late = got.startswith("* guest ") and got.endswith(" is here") or got == f"{person.name}: one moment"
        if got not in leave and not late:
            fail(f"{person.name} should have got {min(leave)!r}, and got {got!r}.")
        leave.discard(got)


def test_a_line_goes_to_everybody_else(port):
    ana, ben, cleo = company(port, "ana", "ben", "cleo")
    ana.says("hello")
    ben.hears("ana: hello")
    cleo.hears("ana: hello")
    ben.says("hello ana", "how are you?")
    ana.hears("ben: hello ana", "ben: how are you?")


def test_nobody_gets_their_own_lines_back(port):
    ana, ben = company(port, "ana", "ben")
    ana.says("is there an echo?")
    ben.hears("ana: is there an echo?")
    ana.hears_nothing("Nobody should get their own lines back")


def test_the_others_are_told_when_somebody_leaves(port):
    ana, ben, cleo = company(port, "ana", "ben", "cleo")
    ben.leaves()
    ana.hears("* ben has left")
    cleo.hears("* ben has left")
    ana.says("now we are two")
    cleo.hears("ana: now we are two")


def test_somebody_who_breaks_off_has_left_too(port):
    ana, ben, cleo = company(port, "ana", "ben", "cleo")
    ben.line.reset()
    ana.hears("* ben has left")
    ana.says("what was that?")
    cleo.hears("* ben has left", "ana: what was that?")


def test_who_says_nothing_holds_nobody_up(port):
    quiet = [Person(port) for _ in range(3)]
    ana, ben = company(port, "ana", "ben")
    ana.says("who are these three?")
    ben.hears("ana: who are these three?")
    for q in quiet:
        q.name = "Somebody without a name"
        q.hears_nothing("Somebody who has not said a name is not in the room and should hear nothing")
    quiet[1].leaves()
    ana.hears_nothing("Nobody should hear of somebody who left without a name")
    quiet[0].says("cleo")
    ana.hears("* cleo is here")


def test_a_line_may_come_in_pieces_and_two_may_come_together(port):
    ana, ben = company(port, "ana", "ben")
    for piece in (b"one li", b"ne, or", b" two?\nit is o", b"ne\nand", b" this\nand that\n"):
        ana.line.send(piece)
        time.sleep(0.03)
    ben.hears("ana: one line, or two?", "ana: it is one", "ana: and this", "ana: and that")


def test_a_hundred_people(port):
    ana, ben = company(port, "ana", "ben")
    crowd = []
    for i in range(98):
        crowd.append(Person(port, f"guest {i}"))
        ana.hears(f"* guest {i} is here")
        ben.hears(f"* guest {i} is here")
    ben.says("quite full today")
    for p in (ana, crowd[-1]):
        p.hears("ben: quite full today")
    for i, p in enumerate(crowd):
        p.leaves()
        ana.hears(f"* guest {i} has left")


@pytest.fixture
def sleeper(port):
    """ana and ben talk while dan is in the room and does not read. What ben hears apart from ana's lines is kept."""
    ana, ben = company(port, "ana", "ben")
    dan = Person(port, "dan", room=4096)
    ana.hears("* dan is here")
    ben.hears("* dan is here")
    others, said = [], 0

    def talk(lines):
        nonlocal said
        for _ in range(lines // 100):
            new = [f"{i} {'x' * 1000}" for i in range(said, said + 100)]
            said += 100
            ana.says(*new)
            for want in new:
                while (got := ben.next("a line of ana's, while dan is in the room and does not read")) != f"ana: {want}":
                    if not got.startswith("* "):
                        fail(f"The lines of one person should arrive in order and whole. After dan stopped reading came {serving.brief(got)}.")
                    others.append(got)

    yield ana, ben, dan, others, talk
    with contextlib.suppress(OSError):
        dan.leaves()


def test_who_does_not_read_holds_nobody_up(sleeper):
    *_, talk = sleeper
    talk(6000)


def test_who_does_not_read_is_shown_out_in_the_end(sleeper):
    ana, _, _, others, talk = sleeper
    # The system itself may keep some four megabytes. These are twelve.
    for _ in range(12):
        talk(1000)
        if others:
            break
    else:
        fail("dan has not read any of 12,000 long lines. Your program should have ended that connection, and it keeps them all.")
    assert others == ["* dan has left"]
    ana.hears("* dan has left")
