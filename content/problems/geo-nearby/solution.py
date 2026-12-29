import math

Place = tuple[str, float, float]


def geohash(lat: float, lon: float, length: int) -> str:
    """The name of the cell with this number of letters."""
    columns, rows = _shape(length)
    column = min(int((lon + 180) / 360 * columns), columns - 1)
    row = min(int((lat + 90) / 180 * rows), rows - 1)
    return _name(column, row, length)


def around(code: str) -> set[str]:
    """The cell and all cells that touch it."""
    columns, rows = _shape(len(code))
    number = 0
    for letter in code:
        number = 32 * number + LETTERS.index(letter)
    column = row = 0
    for i in reversed(range(5 * len(code))):
        bit = number >> i & 1
        if (5 * len(code) - 1 - i) % 2 == 0:
            column = 2 * column + bit
        else:
            row = 2 * row + bit
    return {
        _name((column + dx) % columns, row + dy, len(code))
        for dx in (-1, 0, 1)
        for dy in (-1, 0, 1)
        if 0 <= row + dy < rows
    }


def nearby(
    index: dict[str, list[Place]], lat: float, lon: float, km: float
) -> list[tuple[float, str]]:
    """All places within this distance, the nearest first."""
    if not index:
        return []
    found = []
    for code in around(geohash(lat, lon, len(next(iter(index))))):
        for name, lat2, lon2 in index.get(code, ()):
            away = distance(lat, lon, lat2, lon2)
            if away <= km:
                found.append((away, name))
    return sorted(found)


def _shape(length):
    """How many columns and rows there are with this number of letters."""
    return 2 ** ((5 * length + 1) // 2), 2 ** (5 * length // 2)


def _name(column, row, length):
    """The name of a cell. Its bits come from the column and the row in turns."""
    columns, rows = _shape(length)
    east = f"{column:0{columns.bit_length() - 1}b}"
    north = f"{row:0{rows.bit_length() - 1}b}"
    bits = "".join(a + b for a, b in zip(east, north + " ")).strip()
    return "".join(LETTERS[int(bits[i : i + 5], 2)] for i in range(0, len(bits), 5))


# Ready to use:

LETTERS = "0123456789bcdefghjkmnpqrstuvwxyz"


def distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """The distance of two places on the Earth in kilometers."""
    a, b = math.radians(lat1), math.radians(lat2)
    half = math.sin((b - a) / 2) ** 2
    half += math.cos(a) * math.cos(b) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(half))
