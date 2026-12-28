import math
import re


def choose(request: str, tools: dict[str, str], k: int) -> list[str]:
    """The names of the k tools whose descriptions go best with the request,
    the best one first."""
    ...


def enough(cases: list[tuple[str, str]], tools: dict[str, str]) -> int | None:
    """How many tools have to be shown, so that the right one is always among them."""
    ...
