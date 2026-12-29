from collections import Counter


def count_trees(rules: list[tuple[str, ...]], start: str, words: list[str]) -> int:
    """The number of trees for these words with `start` at the top.

    rules: ("A", "B", "C") for A → B C, and ("A", "word") for A → word.
    """
    pairs = [rule for rule in rules if len(rule) == 3]
    trees = Counter()  # (i, j, symbol): how many for the words i to j - 1
    for i, word in enumerate(words):
        for rule in rules:
            if rule[1:] == (word,):
                trees[i, i + 1, rule[0]] = 1
    n = len(words)
    for length in range(2, n + 1):
        for i in range(n - length + 1):
            j = i + length
            for k in range(i + 1, j):
                for a, b, c in pairs:
                    if left := trees[i, k, b]:
                        trees[i, j, a] += left * trees[k, j, c]
    return trees[0, n, start]
