from typing import NamedTuple


class Chip(NamedTuple):
    flop_per_second: float
    bytes_per_second: float


class Model(NamedTuple):
    weight_bytes: float
    flop_per_token: float
    cache_bytes_per_token: float


def request_seconds(
    chip: Chip, model: Model, prompt: int, answer: int
) -> tuple[float, float]:
    """The seconds of the prefill and of the decoding,
    for a prompt and an answer with so many tokens."""
    ...


def better_upgrade(chip: Chip, model: Model, prompt: int, answer: int) -> str:
    """Whether twice the "arithmetic" or twice the "memory" bandwidth shortens
    the request more."""
    ...
