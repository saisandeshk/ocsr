"""Where several answers would do, a problem says which one counts. These know the rule, and say it when the reader's answer is good in
itself and only breaks that rule. (arguments, what came back, what is right) -> a sentence, or None when it is wrong in another way."""

from collections import Counter


def pair(a, got, want):
    x = a["nums"]
    if len(got) != 2 or got == [-1, -1] or not all(0 <= i < len(x) for i in got):
        return None
    i, j = got
    if i == j:
        return "It uses the same place twice."
    if x[i] + x[j] != a["target"]:
        return None
    if [j, i] == want:
        return "The pair is right. The smaller index comes first."
    return "This pair adds up as well. Of several, the one with the smallest `i` counts, and among those the smallest `j`."


def run(a, got, want):
    if len(got) == 3 and 0 <= got[1] <= got[2] < len(a["nums"]) and sum(a["nums"][got[1] : got[2] + 1]) == got[0] == want[0]:
        return "This run has the same sum. Of several, the one that starts earliest counts, and among those the shortest."


def often(order):
    """The right things, where those that appear equally often stand in another order."""

    def rule(a, got, want):
        of = Counter(a["nums"] if "nums" in a else a["s"])
        first = lambda v: v[0] if isinstance(v, list) else v  # noqa: E731
        if len(got) == len(want) and [of[first(v)] for v in got] == [of[first(v)] for v in want]:
            return order

    return rule


def extremes(a, got, want):
    of = Counter(a["nums"])
    if len(got) == 2 and [of[v] for v in got] == [of[v] for v in want]:
        return "This value appears just as often. Of several, the smaller value counts."


def text(name, good, says):
    return lambda a, got, want: says if isinstance(got, str) and len(got) == len(want) and got in a[name] and good(got, a) else None


def touching(name, says, ends=lambda s: s[1]):
    """Said only where two of them touch, for only there it matters."""

    def rule(a, got, want):
        every = a[name] if name in a else [list(p) for p in zip(*[a[n] for n in name.split()])]
        if any(ends(s) == t[0] for i, s in enumerate(every) for k, t in enumerate(every) if i != k):
            return says

    return rule


def bound(after):
    def rule(a, got, want):
        x = a["nums"]
        if not 0 <= got < len(x) or x[got] != a["target"]:
            return None
        return "There is still an equal value at this index. The place behind all of them is asked for." if after else "There is an equal value further to the left." if got > want else None

    return rule


def order(edges, count):
    def rule(a, got, want):
        at = {v: i for i, v in enumerate(got)}
        if want and sorted(got) == sorted(want) and all(at[b] < at[v] for v, b in a[edges]):
            return "This order works as well. Of all that do, the first in dictionary order counts."

    return rule


def edge(a, got, want):
    left = [e for e in a["edges"]]
    if got not in left:
        return None
    left.remove(got)
    root = {}

    def find(k):
        while root.get(k, k) != k:
            k = root[k]
        return k

    for x, y in left:
        if find(x) == find(y):
            return None
        root[find(x)] = find(y)
    return "Without this edge it is a tree as well. Of several, the one that stands last in `edges` counts."


def start(a, got, want):
    tank, n = 0, len(a["gas"])
    if not 0 <= got < n:
        return None
    for i in range(n):
        tank += a["gas"][(got + i) % n] - a["cost"][(got + i) % n]
        if tank < 0:
            return None
    return "One can start here as well. Of several stations the one with the smallest index counts."


def ones(a, got, want):
    if 0 <= got < len(a["matrix"]) and want >= 0 and sum(a["matrix"][got]) == sum(a["matrix"][want]):
        return "This row has just as many. Of several, the one with the smallest index counts."


def middle(a, got, want):
    x = a["nums"]
    if 0 <= got < len(x) and sum(x[:got]) == sum(x[got + 1 :]):
        return "This index works as well. Of several, the leftmost counts."


def second(a, got, want):
    if a["nums"] and got == max(a["nums"]) and want != got:
        return "This is the largest value itself. The next one that is different from it is asked for."


def word(a, got, want):
    if isinstance(got, str) and len(got) == len(want) and got in a["words"]:
        return "This word is as long. Of several, the first in dictionary order counts."


def records(a, got, want):
    of = dict(map(tuple, a["records"]))
    if sorted(got) == sorted(want) and [of.get(n) for n in got] == [of.get(n) for n in want]:
        return "Where two have the same score, the name that comes first in the alphabet goes first."


def windows(a, got, want):
    if isinstance(got, str) and len(got) == len(want) and not Counter(a["t"]) - Counter(got) and got in a["s"]:
        return "This piece is as short. Of several, the leftmost counts."


BY_VALUE = "Of those that appear equally often, the smaller one goes first."
RULES = {
    "two-sum-first-pair": pair,
    "max-subarray-range": run,
    "top-k-frequent": often(BY_VALUE),
    "top-characters": often("Of those that appear equally often, the one that comes first in the alphabet goes first."),
    "frequency-extremes": extremes,
    "sort-records": records,
    "longest-palindromic-substring": text("s", lambda g, a: g == g[::-1], "This one is as long. Of several, the one that starts earliest counts."),
    "minimum-window-substring": windows,
    "merge-intervals": lambda a, got, want: next((f"`{s}` and `{t}` touch at {t[0]}, and what touches is merged as well." for s in got for t in got if s is not t and s[1:] == t[:1]), None),
    "minimum-platforms": touching("arrivals departures", "A train that arrives while another one leaves needs a platform of its own."),
    "activity-selection": touching("starts ends", "One that starts when another ends does not overlap with it."),
    "non-overlapping-intervals": touching("intervals", "Two that only touch do not overlap."),
    "job-scheduling-with-profit": touching("jobs", "A job that starts when another ends does not overlap with it."),
    "lower-bound": bound(False),
    "upper-bound": bound(True),
    "course-schedule-order": order("prerequisites", "num_courses"),
    "redundant-connection": edge,
    "gas-station": start,
    "row-with-most-ones": ones,
    "pivot-index": middle,
    "second-largest": second,
    "longest-word-built-one-letter-at-a-time": word,
}


def broken(name, args, got, want):
    try:
        return name in RULES and RULES[name](args, got, want) or None
    except (TypeError, ValueError, KeyError, IndexError, AttributeError):
        return None  # the answer is of another kind altogether
