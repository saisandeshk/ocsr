def play(
    steps: list[tuple[str, float, bool]], messages: list[tuple[float, str, str]]
) -> tuple[list[tuple[float, str, str]], list[str]]:
    """What happens when messages come in while an agent works,
    and which of them are left for afterwards."""
    ...
