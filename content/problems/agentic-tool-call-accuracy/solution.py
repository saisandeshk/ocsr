import json
from collections import Counter

Call = tuple[str, dict]


def _precision_recall_f1(made: list, wanted: list) -> tuple[float, float, float]:
    """How two lists of keys agree, each key used as often as it is there."""
    if not made and not wanted:
        return 1.0, 1.0, 1.0
    matches = (Counter(made) & Counter(wanted)).total()
    if matches == 0:
        return 0.0, 0.0, 0.0
    # 2PR / (P + R), with the fractions multiplied out.
    return (
        matches / len(made),
        matches / len(wanted),
        2 * matches / (len(made) + len(wanted)),
    )


def tool_call_metrics(predicted: list[Call], expected: list[Call]) -> dict[str, float]:
    """precision, recall and f1 for whole calls (name, arguments),
    and name_f1 for the names alone."""

    def whole(calls):
        return [
            (name, json.dumps(arguments, sort_keys=True)) for name, arguments in calls
        ]

    def names(calls):
        return [name for name, _ in calls]

    precision, recall, f1 = _precision_recall_f1(whole(predicted), whole(expected))
    _, _, name_f1 = _precision_recall_f1(names(predicted), names(expected))
    return {"precision": precision, "recall": recall, "f1": f1, "name_f1": name_f1}
