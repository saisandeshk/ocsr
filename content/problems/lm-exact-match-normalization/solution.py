import string
from collections import Counter


def normalize_answer(s: str) -> str:
    """Small letters, no punctuation, none of the words a, an, the,
    and single spaces."""
    letters = "".join(c for c in s.lower() if c not in string.punctuation)
    return " ".join(word for word in letters.split() if word not in ("a", "an", "the"))


def exact_match(prediction: str, golds: list[str]) -> float:
    """1.0 if the prediction equals one of the references after
    normalizing, or else 0.0."""
    return float(
        normalize_answer(prediction) in [normalize_answer(gold) for gold in golds]
    )


def token_f1(prediction: str, gold: str) -> float:
    """The harmonic mean of precision and recall of the words, from 0.0 to 1.0."""
    said, wanted = normalize_answer(prediction).split(), normalize_answer(gold).split()
    if not said or not wanted:
        return float(said == wanted)
    common = sum((Counter(said) & Counter(wanted)).values())
    if common == 0:
        return 0.0
    precision, recall = common / len(said), common / len(wanted)
    return 2 * precision * recall / (precision + recall)
