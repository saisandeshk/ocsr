import re

ANSWERS = ["allow", "ask", "deny"]


def decide(command: str, rules: list[tuple[str, str]]) -> str:
    """Whether this line may run: "allow", "ask" or "deny"."""
    ...
