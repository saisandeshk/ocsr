import re


def unsupported(answer: str, sources: list[str]) -> list[str]:
    """The numbers without support in the sources that their sentences name,
    and marks without a source."""
    ...


# Ready to use:
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
NUMBER = re.compile(r"\[\d+\]|\d+(?:,\d{3})*(?:\.\d+)?")
