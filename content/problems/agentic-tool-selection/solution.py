import math
import re


def choose(request: str, tools: dict[str, str], k: int) -> list[str]:
    """The names of the k tools whose descriptions go best with the request,
    the best one first."""
    asked = _words(request)
    has = {name: _words(text) for name, text in tools.items()}
    weight = {
        w: math.log(len(tools) / n)
        for w in asked
        if (n := sum(w in words for words in has.values()))
    }
    scores = {
        name: round(sum(weight[w] for w in sorted(asked & words)), 9)
        for name, words in has.items()
    }
    ranked = sorted(
        (name for name in tools if scores[name] > 0), key=lambda name: -scores[name]
    )
    return ranked[:k]


def enough(cases: list[tuple[str, str]], tools: dict[str, str]) -> int | None:
    """How many tools have to be shown, so that the right one is always among them."""
    most = 0
    for request, name in cases:
        ranked = choose(request, tools, len(tools))
        if name not in ranked:
            return None
        most = max(most, ranked.index(name) + 1)
    return most


def _words(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.lower()))
