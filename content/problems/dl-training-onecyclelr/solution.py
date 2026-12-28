import math


def glide(start: float, end: float, share: float) -> float:
    """From start (share 0) to end (share 1) along half a cosine."""
    return end + (start - end) / 2 * (1 + math.cos(math.pi * share))


def one_cycle(step: int, total_steps: int, max_lr: float) -> tuple[float, float]:
    """The learning rate and the momentum for this step, counted from 0."""
    peak = 0.3 * total_steps - 1
    if step <= peak:
        share = step / peak
        return glide(max_lr / 25, max_lr, share), glide(0.95, 0.85, share)
    share = (step - peak) / (total_steps - 1 - peak)
    return glide(max_lr, max_lr / 25e4, share), glide(0.85, 0.95, share)
