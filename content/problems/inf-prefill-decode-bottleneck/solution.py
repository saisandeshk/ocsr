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

    def one_pass(tokens: int, cached: int) -> float:
        arithmetic = tokens * model.flop_per_token / chip.flop_per_second
        reading = (
            model.weight_bytes + cached * model.cache_bytes_per_token
        ) / chip.bytes_per_second
        return max(arithmetic, reading)

    # The first token of the answer comes out of the prefill.
    return one_pass(prompt, 0), float(
        sum(one_pass(1, prompt + k) for k in range(answer - 1))
    )


def better_upgrade(chip: Chip, model: Model, prompt: int, answer: int) -> str:
    """Whether twice the "arithmetic" or twice the "memory" bandwidth shortens
    the request more."""
    arithmetic = chip._replace(flop_per_second=2 * chip.flop_per_second)
    memory = chip._replace(bytes_per_second=2 * chip.bytes_per_second)
    faster = sum(request_seconds(arithmetic, model, prompt, answer)) < sum(
        request_seconds(memory, model, prompt, answer)
    )
    return "arithmetic" if faster else "memory"
