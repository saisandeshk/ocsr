from typing import NamedTuple


class Gpu(NamedTuple):
    flop_per_second: float
    bytes_per_second: float
    memory_bytes: float


class Model(NamedTuple):
    weight_bytes: float
    flop_per_token: float
    cache_bytes_per_token: float


def _bytes(model: Model, batch: int, context: int) -> float:
    """The weights and the caches: what has to be in memory,
    and what each step reads."""
    return model.weight_bytes + batch * context * model.cache_bytes_per_token


def step_seconds(gpu: Gpu, model: Model, batch: int, context: int) -> float:
    """How long it takes to write one token for each of batch conversations with context
    tokens in the cache."""
    reading = _bytes(model, batch, context) / gpu.bytes_per_second
    arithmetic = batch * model.flop_per_token / gpu.flop_per_second
    return max(reading, arithmetic)


def largest_batch(
    gpu: Gpu, model: Model, context: int, limit: float
) -> tuple[int, str]:
    """The largest batch that fits and whose steps take at most limit seconds,
    and what stops it: "memory" or "time"."""
    batch = 0
    while True:
        if _bytes(model, batch + 1, context) > gpu.memory_bytes:
            return batch, "memory"
        if step_seconds(gpu, model, batch + 1, context) > limit:
            return batch, "time"
        batch += 1
