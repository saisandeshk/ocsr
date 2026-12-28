import re


def unsupported(answer: str, sources: list[str]) -> list[str]:
    """The numbers without support in the sources that their sentences name,
    and marks without a source."""
    known = [
        [_value(x) for x in NUMBER.findall(text) if x[0] != "["] for text in sources
    ]
    found = []
    for sentence in SENTENCE_END.split(answer):
        parts = NUMBER.findall(sentence)
        marks = [int(x[1:-1]) for x in parts if x[0] == "["]
        values = [v for i in marks if 1 <= i <= len(sources) for v in known[i - 1]]
        for x in parts:
            if x[0] == "[":
                good = 1 <= int(x[1:-1]) <= len(sources)
            else:
                unit = 10.0 ** -len(x.partition(".")[2])
                good = any(abs(v - _value(x)) <= unit / 2 + 1e-9 for v in values)
            if not good:
                found.append(x)
    return found


def _value(text: str) -> float:
    return float(text.replace(",", ""))


# Ready to use:
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
NUMBER = re.compile(r"\[\d+\]|\d+(?:,\d{3})*(?:\.\d+)?")
