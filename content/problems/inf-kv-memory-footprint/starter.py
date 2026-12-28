def bytes_per_token(layers: int, kv_heads: int, head_dim: int, itemsize: int) -> int:
    """The size of the keys and values of one token in all layers."""
    ...


def cost(
    way: dict, tokens: int, pause: float, size: int, memory: float, speed: float
) -> float:
    """What it costs to have a conversation back after a pause, in seconds of the card.

    way: its "name", and for a memory also "price" and "bandwidth".
    size: bytes for each token.
    memory: bytes on the card. speed: tokens that it computes in a second.
    """
    ...


def cheapest(
    ways: list[dict], tokens: int, pause: float, size: int, memory: float, speed: float
) -> str:
    """The name of the way that costs least for this pause."""
    ...
