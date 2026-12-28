import copy
from collections.abc import Callable

Model = Callable[[dict], float]


class Shadow:
    """Answers with the live model, and writes down what the candidate
    would have said."""

    def __init__(self, live: Model, candidate: Model):
        self.live, self.candidate = live, candidate
        self.log: list[dict] = []

    def __call__(self, request: dict) -> float:
        """What the live model says."""
        entry = {
            "request": copy.deepcopy(request),
            "live": None,
            "candidate": None,
            "error": None,
        }
        entry["live"] = self.live(copy.deepcopy(request))
        try:
            entry["candidate"] = self.candidate(copy.deepcopy(request))
        except Exception as e:
            entry["error"] = type(e).__name__
        self.log.append(entry)
        return entry["live"]

    def report(self, tolerance: float) -> dict:
        """requests, errors, and the share of the requests without an error
        in which both agree."""
        gaps = [abs(e["live"] - e["candidate"]) for e in self.log if e["error"] is None]
        return {
            "requests": len(self.log),
            "errors": len(self.log) - len(gaps),
            "agree": sum(gap <= tolerance for gap in gaps) / len(gaps)
            if gaps
            else None,
        }
