from collections import Counter


def build_vocabulary(
    token_lists: list[list[str]], min_freq: int = 1, unk_token: str = "<unk>"
) -> dict[str, int]:
    """A number for each piece that appears at least min_freq times,
    the most frequent first. unk_token has 0."""
    counts = Counter(token for tokens in token_lists for token in tokens)
    vocab = {unk_token: 0}
    for token in sorted(counts, key=lambda t: (-counts[t], t)):
        if counts[token] >= min_freq and token != unk_token:
            vocab[token] = len(vocab)
    return vocab


def encode_with_unk(
    tokens: list[str], vocab: dict[str, int], unk_token: str = "<unk>"
) -> list[int]:
    """The numbers of the pieces.

    Those that are not in vocab get the number of unk_token.
    """
    return [vocab.get(token, vocab[unk_token]) for token in tokens]
