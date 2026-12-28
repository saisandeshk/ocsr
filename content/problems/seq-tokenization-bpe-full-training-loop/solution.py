from _load import load_solution

_step = load_solution("seq-tokenization-bpe-single-merge")
bpe_single_merge_step, merge_pair = _step.bpe_single_merge_step, _step.merge_pair


def train_bpe(
    corpus: list[list[str]], num_merges: int
) -> tuple[list[list[str]], list[tuple[str, str]]]:
    """Merges the most frequent pair again and again.

    Returns the corpus at the end, and all merges in their order.
    """
    merges = []
    while len(merges) < num_merges and any(len(word) > 1 for word in corpus):
        corpus, pair = bpe_single_merge_step(corpus)
        merges.append(pair)
    return corpus, merges


def apply_merges(tokens: list[str], merges: list[tuple[str, str]]) -> list[str]:
    """The pieces of a new word, from its letters and the merges."""
    corpus = [tokens]
    for pair in merges:
        corpus = merge_pair(corpus, pair)
    return corpus[0]
