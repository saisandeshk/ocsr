import math

Place = tuple[str, float, float]


def geohash(lat: float, lon: float, length: int) -> str:
    """The name of the cell with this number of letters."""
    ...


def around(code: str) -> set[str]:
    """The cell and all cells that touch it."""
    ...


def nearby(
    index: dict[str, list[Place]], lat: float, lon: float, km: float
) -> list[tuple[float, str]]:
    """All places within this distance, the nearest first."""
    ...


# Ready to use:

LETTERS = "0123456789bcdefghjkmnpqrstuvwxyz"


def distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """The distance of two places on the Earth in kilometers."""
    a, b = math.radians(lat1), math.radians(lat2)
    half = math.sin((b - a) / 2) ** 2
    half += math.cos(a) * math.cos(b) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(half))
