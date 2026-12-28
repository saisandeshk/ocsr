import re

ANSWERS = ["allow", "ask", "deny"]


def decide(command: str, rules: list[tuple[str, str]]) -> str:
    """Whether this line may run: "allow", "ask" or "deny"."""
    parts = [x for x in re.split(r"[;&|\n]+", command) if x.strip()]
    return max((_one(x, rules) for x in parts), key=ANSWERS.index, default="ask")


def _one(part: str, rules: list[tuple[str, str]]) -> str:
    words = part.split()
    answer = max(
        (a for a, pattern in rules if _matches(pattern.split(), words)),
        key=ANSWERS.index,
        default="ask",
    )
    if answer == "allow" and re.search(r"\$\(|<\(|`|>", part):
        return "ask"
    return answer


def _matches(pattern: list[str], words: list[str]) -> bool:
    if pattern[-1:] == ["*"]:
        return words[: len(pattern) - 1] == pattern[:-1]
    return words == pattern
