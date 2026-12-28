import math


def gain(without: list[float], unanswered: list[float], answered: list[float]) -> float:
    """How much the answer of the tool lowers the loss on the tokens that follow."""
    return min(_loss(without), _loss(unanswered)) - _loss(answered)


def annotate(text: str, calls: list[dict], least: float) -> str:
    """The text with those calls written into it that help by at least `least`."""
    best = {}
    for c in calls:
        g = gain(c["without"], c["unanswered"], c["answered"])
        if g >= least and (c["at"] not in best or g > best[c["at"]][0]):
            best[c["at"]] = (g, c)
    for at in sorted(best, reverse=True):
        c = best[at][1]
        text = f"{text[:at]}[{c['call']} -> {c['answer']}] {text[at:]}"
    return text


def _loss(p: list[float]) -> float:
    return -sum(w * math.log(x) for w, x in zip([5, 4, 3, 2, 1], p, strict=False)) / 15
