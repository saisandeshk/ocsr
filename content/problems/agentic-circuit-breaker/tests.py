import pytest

from _load import load_solution

S = load_solution(__file__)


class Service:
    """A service that is up or down, with a clock and a breaker in front of it."""

    def __init__(self, limit=3, pause=30):
        self.now, self.up, self.asked, self.takes = 100.0, True, 0, 0
        self.breaker = S.Breaker(limit, pause, lambda: self.now)

    def work(self):
        self.asked += 1
        self.now += self.takes
        if not self.up:
            raise TimeoutError
        return "answer"

    def ask(self, at=None):
        """What a call gives: "answer", "failed" or "refused"."""
        if at is not None:
            self.now = at
        before = self.asked
        try:
            result = self.breaker.call(self.work)
        except S.Refused:
            assert self.asked == before, (
                "the service was asked, although the call was refused"
            )
            return "refused"
        except TimeoutError:
            result = "failed"
        assert self.asked == before + 1, "the service was not asked exactly once"
        return result


def broken(limit=3, pause=30):
    """A service that has gone down at second 100, with an open breaker."""
    service = Service(limit, pause)
    service.up = False
    for _ in range(limit):
        assert service.ask() == "failed"
    return service


def test_results_and_errors_go_through():
    service = Service()
    assert service.ask() == "answer"
    service.up = False
    assert service.ask() == "failed"
    with pytest.raises(KeyError):
        service.breaker.call(lambda: {}["missing"])


def test_after_the_limit_the_service_is_not_asked():
    service = broken(limit=3)
    assert [service.ask() for _ in range(5)] == ["refused"] * 5 and service.asked == 3


def test_a_success_sets_the_count_back():
    service = Service(limit=3)
    for up in [False, False, True, False, False, True]:
        service.up = up
        assert service.ask() == ("answer" if up else "failed")


def test_after_the_pause_a_success_closes_it():
    service = broken(limit=3, pause=30)
    service.up = True
    assert service.ask(at=129.9) == "refused"
    assert [service.ask(at=130), service.ask(), service.ask()] == ["answer"] * 3
    service.up = False
    assert [service.ask() for _ in range(4)] == [
        "failed",
        "failed",
        "failed",
        "refused",
    ], "it counts from 0 again"


def test_after_a_failed_trial_it_waits_for_a_whole_pause():
    service = broken(limit=3, pause=30)
    assert service.ask(at=150) == "failed"
    assert [service.ask(at=t) for t in (150, 160, 179)] == ["refused"] * 3
    assert service.ask(at=180) == "failed"


def test_refused_calls_do_not_make_the_pause_longer():
    service = broken(limit=1, pause=10)
    service.up = True
    assert [service.ask(at=100 + t) for t in range(1, 12)] == ["refused"] * 9 + [
        "answer"
    ] * 2


def test_the_pause_begins_when_the_failure_is_known():
    service = Service(limit=1, pause=30)
    service.up, service.takes = False, 20
    assert service.ask(at=100) == "failed" and service.now == 120
    assert service.ask(at=149) == "refused"
    assert service.ask(at=150) == "failed"


def test_during_a_trial_all_others_are_refused():
    service = broken(limit=2, pause=30)
    service.now, service.up = 200, True
    during = []

    def slow():
        during.append(service.ask())
        service.now += 1000
        during.append(service.ask())
        return "trial"

    assert service.breaker.call(slow) == "trial" and during == ["refused", "refused"]
    assert service.ask() == "answer"


def test_each_breaker_counts_for_itself():
    first, second = broken(limit=2), Service(limit=2)
    assert first.ask() == "refused" and second.ask() == "answer"
