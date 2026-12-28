import re

NUMBER = re.compile(r"(?:(?<![\w)\]])-)?(?:\d{1,3}(?:,\d{3}(?!\d))+|\d+)(?:\.\d+)?")


def final_number(text: str) -> float | None:
    """The number that the text gives as its answer: from a box, after "answer is",
    or the last one."""
    boxes = re.findall(r"\\boxed\{([^}]*)\}", text)
    before, sign, after = text.lower().rpartition("answer is")
    if boxes:
        found = NUMBER.findall(boxes[-1])[:1]
    elif sign:
        found = NUMBER.findall(after)[:1]
    else:
        found = NUMBER.findall(text)[-1:]
    return float(found[0].replace(",", "")) if found else None


def accuracy(texts: list[str], answers: list[float]) -> float:
    """The share of texts whose number is the right answer."""
    found = [final_number(text) for text in texts]
    right = [
        f is not None and abs(f - answer) <= 1e-6 for f, answer in zip(found, answers)
    ]
    return sum(right) / len(right)
