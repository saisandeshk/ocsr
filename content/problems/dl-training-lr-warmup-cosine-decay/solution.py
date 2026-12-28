import math


def linear_warmup_lr(step: int, warmup_steps: int, base_lr: float) -> float:
    """From 0 at step 0 to base_lr at warmup_steps in a straight line,
    and base_lr from then on."""
    return base_lr * min(1.0, step / warmup_steps)


def cosine_decay_lr(
    step: int, total_steps: int, base_lr: float, min_lr: float = 0.0
) -> float:
    """From base_lr at step 0 to min_lr at total_steps along half a cosine,
    and min_lr from then on."""
    share = min(1.0, step / total_steps)
    return min_lr + 0.5 * (base_lr - min_lr) * (1 + math.cos(math.pi * share))


def warmup_cosine_lr(
    step: int, warmup_steps: int, total_steps: int, base_lr: float, min_lr: float = 0.0
) -> float:
    """Up during the first warmup_steps, then down until total_steps,
    which counts both parts."""
    if step < warmup_steps:
        return linear_warmup_lr(step, warmup_steps, base_lr)
    return cosine_decay_lr(
        step - warmup_steps, total_steps - warmup_steps, base_lr, min_lr
    )
