from fractions import Fraction


def angle(n: int) -> Fraction:
    """The angle of a regular polygon with n corners, in degrees."""
    return 180 - Fraction(360, n)


def corners(degrees: int) -> list[tuple[int, ...]]:
    """All ways to fill an angle with the corners of regular polygons, each as the
    numbers of corners in increasing order."""

    def fill(left, tiles, n):
        """The ways with so many tiles, none with fewer than n corners."""
        if tiles == 0:
            return [()] if left == 0 else []
        ways = []
        # The first tile has the smallest angle, so at most the average.
        while angle(n) * tiles <= left < 180 * tiles:
            ways += [(n, *way) for way in fill(left - angle(n), tiles - 1, n)]
            n += 1
        return ways

    return sorted(way for tiles in range(1, 7) for way in fill(degrees, tiles, 3))
