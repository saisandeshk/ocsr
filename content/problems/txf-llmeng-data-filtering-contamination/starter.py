from collections.abc import Iterable

FAULTS = ["length", "word length", "symbols", "cut lines", "lists", "stop words"]
STOP_WORDS = {"the", "be", "to", "of", "and", "that", "have", "with"}


def faults(page: str) -> list[str]:
    """The names of all faults that a page has, in the order of FAULTS."""
    ...


def clean(pages: Iterable[str]) -> tuple[list[str], dict[str, int]]:
    """The pages without a fault, and for each fault the number of pages that have
    only this one."""
    ...
