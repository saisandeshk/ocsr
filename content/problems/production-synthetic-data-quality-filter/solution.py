import re
from collections import Counter


def agreed(answers: list, needed: int):
    """The most frequent answer if at least `needed` attempts gave it and no other
    is as frequent, or None."""
    best = Counter(a for a in answers if a is not None).most_common(2)
    if not best or best[0][1] < needed or len(best) == 2 and best[1][1] == best[0][1]:
        return None
    return best[0][0]


def likeness(one: str, other: str) -> float:
    """The words that both texts have, divided by all words in either.

    Numbers do not count.
    """
    a, b = (set(re.findall(r"[^\W\d_]+", text.lower())) for text in (one, other))
    return len(a & b) / len(a | b) if a | b else 1.0


def select(candidates: list[dict], needed: int, limit: float) -> list[dict]:
    """The candidates with an answer that is agreed on and a question unlike all before,
    with both of them."""
    kept = []
    for candidate in candidates:
        question, answer = candidate["question"], agreed(candidate["answers"], needed)
        if answer is not None and all(
            likeness(question, k["question"]) < limit for k in kept
        ):
            kept.append({"question": question, "answer": answer})
    return kept
