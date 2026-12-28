from typing import NamedTuple


class Gpu(NamedTuple):
    flop_per_second: float
    bytes_per_second: float
    memory_bytes: float


class Model(NamedTuple):
    weight_bytes: float
    flop_per_token: float
    cache_bytes_per_token: float


def step_seconds(gpu: Gpu, model: Model, batch: int, context: int) -> float:
    """How long it takes to write one token for each of batch conversations with context
    tokens in the cache."""
    ...


def largest_batch(
    gpu: Gpu, model: Model, context: int, limit: float
) -> tuple[int, str]:
    """The largest batch that fits and whose steps take at most limit seconds,
    and what stops it: "memory" or "time"."""
    ...
