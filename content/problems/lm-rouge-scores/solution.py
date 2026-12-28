def in_common(candidate: list[str], reference: list[str]) -> list[str]:
    """The longest list of words that stands in both texts in the same order,
    with any gaps."""
    table = [[0] * (len(reference) + 1) for _ in range(len(candidate) + 1)]
    for i, ours in enumerate(candidate, 1):
        for j, theirs in enumerate(reference, 1):
            table[i][j] = (
                table[i - 1][j - 1] + 1
                if ours == theirs
                else max(table[i - 1][j], table[i][j - 1])
            )

    words, i, j = [], len(candidate), len(reference)
    while table[i][j]:
        if candidate[i - 1] == reference[j - 1]:
            i, j = i - 1, j - 1
            words.append(candidate[i])
        elif table[i - 1][j] == table[i][j]:
            i -= 1
        else:
            j -= 1
    return words[::-1]


def rouge_l(candidate: list[str], reference: list[str]) -> tuple[float, float, float]:
    """Precision, recall and their harmonic mean for the words that both texts
    have in common."""
    shared = len(in_common(candidate, reference))
    if shared == 0:
        return 0.0, 0.0, 0.0
    precision, recall = shared / len(candidate), shared / len(reference)
    return precision, recall, 2 * precision * recall / (precision + recall)
