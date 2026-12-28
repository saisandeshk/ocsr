from collections.abc import Iterable

FAULTS = ["length", "word length", "symbols", "cut lines", "lists", "stop words"]
STOP_WORDS = {"the", "be", "to", "of", "and", "that", "have", "with"}


def faults(page: str) -> list[str]:
    """The names of all faults that a page has, in the order of FAULTS."""
    words = page.split()
    lines = [line.strip() for line in page.splitlines() if line.strip()]
    found = {
        "length": not 50 <= len(words) <= 100_000,
        "stop words": len(STOP_WORDS & set(page.lower().split())) < 2,
    }
    if words:
        share = lambda things, test: sum(map(test, things)) / len(things)
        found["word length"] = not 3 <= share(words, len) <= 10
        found["symbols"] = share(words, lambda w: any(c.isalpha() for c in w)) < 0.8
        found["cut lines"] = (
            share(lines, lambda line: line.endswith(("...", "…"))) > 0.3
        )
        found["lists"] = (
            share(lines, lambda line: line.startswith(("-", "*", "•"))) > 0.9
        )
    return [name for name in FAULTS if found.get(name)]


def clean(pages: Iterable[str]) -> tuple[list[str], dict[str, int]]:
    """The pages without a fault, and for each fault the number of pages that have
    only this one."""
    kept, alone = [], dict.fromkeys(FAULTS, 0)
    for page in pages:
        found = faults(page)
        if not found:
            kept.append(page)
        elif len(found) == 1:
            alone[found[0]] += 1
    return kept, alone
