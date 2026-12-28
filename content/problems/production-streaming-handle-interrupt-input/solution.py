def play(
    steps: list[tuple[str, float, bool]], messages: list[tuple[float, str, str]]
) -> tuple[list[tuple[float, str, str]], list[str]]:
    """What happens when messages come in while an agent works,
    and which of them are left for afterwards."""
    log, read, now = [], set(), 0
    stop = next((time for time, kind, _ in messages if kind == "stop"), float("inf"))
    for i, (name, seconds, can_stop) in enumerate(steps):
        end = now + seconds
        if stop < end and can_stop:
            log += [(stop, "cut", name), (stop, "stopped", "")]
            break
        now = end
        log.append((now, "done", name))
        if stop <= now:
            log.append((now, "stopped", ""))
            break
        if i + 1 < len(steps):
            for k, (time, kind, text) in enumerate(messages):
                if kind == "note" and time <= now and k not in read:
                    read.add(k)
                    log.append((now, "read", text))
    left = [
        text
        for k, (_, kind, text) in enumerate(messages)
        if kind != "stop" and k not in read
    ]
    return log, left
