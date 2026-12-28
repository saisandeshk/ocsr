from _load import load_solution

whitespace_tokenize = load_solution(
    "seq-tokenization-whitespace-char"
).whitespace_tokenize
encode_with_unk = load_solution("seq-tokenization-vocabulary-building").encode_with_unk


def encode(text: str, vocab: dict[str, int], unk_token: str = "<unk>") -> list[int]:
    """The numbers of the pieces of a text, cut at white space."""
    return encode_with_unk(whitespace_tokenize(text), vocab, unk_token)


def build_inverse_vocab(vocab: dict[str, int]) -> dict[int, str]:
    """From number to piece."""
    return {number: token for token, number in vocab.items()}


def decode(ids: list[int], vocab: dict[str, int]) -> str:
    """The text for these numbers, with one blank between two pieces."""
    tokens = build_inverse_vocab(vocab)
    return " ".join(tokens[i] for i in ids)
