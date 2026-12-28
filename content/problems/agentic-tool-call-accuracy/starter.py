import json
from collections import Counter

Call = tuple[str, dict]


def tool_call_metrics(predicted: list[Call], expected: list[Call]) -> dict[str, float]:
    """precision, recall and f1 for whole calls (name, arguments),
    and name_f1 for the names alone."""
    ...
