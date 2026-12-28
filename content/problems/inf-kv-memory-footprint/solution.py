def bytes_per_token(layers: int, kv_heads: int, head_dim: int, itemsize: int) -> int:
    """The size of the keys and values of one token in all layers."""
    return 2 * layers * kv_heads * head_dim * itemsize


def cost(
    way: dict, tokens: int, pause: float, size: int, memory: float, speed: float
) -> float:
    """What it costs to have a conversation back after a pause, in seconds of the card.

    way: its "name", and for a memory also "price" and "bandwidth".
    size: bytes for each token.
    memory: bytes on the card. speed: tokens that it computes in a second.
    """
    if way["name"] == "again":
        return tokens / speed
    room = tokens * size
    return way["price"] * room / memory * pause + room / way["bandwidth"]


def cheapest(
    ways: list[dict], tokens: int, pause: float, size: int, memory: float, speed: float
) -> str:
    """The name of the way that costs least for this pause."""
    return min(ways, key=lambda way: cost(way, tokens, pause, size, memory, speed))[
        "name"
    ]
