from typing import NamedTuple


class Server(NamedTuple):
    name: str
    dollars_per_hour: float
    bytes_per_second: float
    flop_per_second: float


def step_seconds(
    server: Server, weight_bytes: float, flop_per_token: float, batch: int
) -> float:
    """How long one step lasts, in seconds.

    It writes one token for each of batch conversations.
    """
    reading = weight_bytes / server.bytes_per_second
    arithmetic = batch * flop_per_token / server.flop_per_second
    return max(reading, arithmetic)


def dollars_per_million(
    server: Server, weight_bytes: float, flop_per_token: float, batch: int
) -> float:
    """What a million tokens cost on a server that is always busy, in dollars."""
    step = (
        server.dollars_per_hour
        / 3600
        * step_seconds(server, weight_bytes, flop_per_token, batch)
    )
    return step / batch * 1e6


def cheapest(
    servers: list[Server], weight_bytes: float, flop_per_token: float, batch: int
) -> str:
    """The name of the server whose tokens cost the least. Of equal ones, the first."""
    return min(
        servers,
        key=lambda s: dollars_per_million(s, weight_bytes, flop_per_token, batch),
    ).name
