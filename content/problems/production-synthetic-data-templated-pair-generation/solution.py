import hashlib
import string


def make_pairs(rows: list[dict], templates: list[tuple[str, str]]) -> list[dict]:
    """Questions and answers for all rows, as dicts with "question", "answer" and "row".

    Questions that have more than one answer are left out.
    """
    pairs, answers = [], {}
    for question, answer in templates:
        columns = [
            name
            for _, name, _, _ in string.Formatter().parse(question + answer)
            if name
        ]
        for number, row in enumerate(rows):
            if any(row.get(name) is None for name in columns):
                continue
            pair = {
                "question": question.format(**row),
                "answer": answer.format(**row),
                "row": number,
            }
            known = answers.setdefault(pair["question"], set())
            if pair["answer"] not in known:
                pairs.append(pair)
            known.add(pair["answer"])
    return [pair for pair in pairs if len(answers[pair["question"]]) == 1]


def split(pairs: list[dict], share: float, seed: int) -> tuple[list[dict], list[dict]]:
    """The pairs for the training and those for the test.

    All pairs of a row stay together.
    """
    test = [chance(pair["row"], seed) < share for pair in pairs]
    return [p for p, t in zip(pairs, test) if not t], [
        p for p, t in zip(pairs, test) if t
    ]


def chance(row: int, seed: int) -> float:
    digest = hashlib.blake2b(f"{seed} {row}".encode(), digest_size=8).digest()
    return int.from_bytes(digest) / 2**64
