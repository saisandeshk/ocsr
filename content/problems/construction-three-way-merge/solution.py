Conflict = tuple[list[str], list[str]]


def merge(
    base: list[str], ours: list[str], theirs: list[str]
) -> list[str | Conflict]:
    """Both changes of the same text in one. Where they contradict each other,
    a pair of the two versions stands in place of the lines."""
    in_ours, in_theirs = matches(base, ours), matches(base, theirs)
    fixed = [
        (b, in_ours[b], in_theirs[b])
        for b in range(len(base))
        if b in in_ours and b in in_theirs
    ]
    result = []
    i = j = k = 0
    for b, o, t in [*fixed, (len(base), len(ours), len(theirs))]:
        result += choose(base[i:b], ours[j:o], theirs[k:t])
        result += base[b : b + 1]
        i, j, k = b + 1, o + 1, t + 1
    return result


def choose(
    base: list[str], ours: list[str], theirs: list[str]
) -> list[str | Conflict]:
    """What becomes of a piece between two lines that all three have."""
    if ours == theirs or theirs == base:
        return ours
    if ours == base:
        return theirs
    return [(ours, theirs)]


def revert(
    now: list[str], before: list[str], after: list[str]
) -> list[str | Conflict]:
    """The text of today without the change that led from before to after."""
    return merge(after, now, before)


# Ready to use:


def matches(a: list[str], b: list[str]) -> dict[int, int]:
    """Which lines of a are still there in b: from the number of a line in a to its
    number in b. As many as possible, and in the same order in both."""
    longest = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in reversed(range(len(a))):
        for j in reversed(range(len(b))):
            longest[i][j] = (
                longest[i + 1][j + 1] + 1
                if a[i] == b[j]
                else max(longest[i + 1][j], longest[i][j + 1])
            )
    found, i, j = {}, 0, 0
    while i < len(a) and j < len(b):
        if a[i] == b[j]:
            found[i] = j
            i, j = i + 1, j + 1
        elif longest[i + 1][j] >= longest[i][j + 1]:
            i += 1
        else:
            j += 1
    return found
