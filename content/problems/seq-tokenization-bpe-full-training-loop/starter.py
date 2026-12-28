from _load import load_solution

_step = load_solution("seq-tokenization-bpe-single-merge")
bpe_single_merge_step, merge_pair = _step.bpe_single_merge_step, _step.merge_pair


def train_bpe(
    corpus: list[list[str]], num_merges: int
) -> tuple[list[list[str]], list[tuple[str, str]]]:
    """Merges the most frequent pair again and again.

    Returns the corpus at the end, and all merges in their order.
    """
    ...


def apply_merges(tokens: list[str], merges: list[tuple[str, str]]) -> list[str]:
    """The pieces of a new word, from its letters and the merges."""
    ...
