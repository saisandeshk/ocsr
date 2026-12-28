def expected_tokens_accepted(alpha: float, gamma: int) -> float:
    """How many tokens one run of the large model gives on average.

    alpha: the probability that a drafted token is kept.
    gamma: how many tokens are drafted.
    """
    # Place k gets into the text if it and all before it are kept.
    # Place 0 is the token of the large model.
    return float(sum(alpha**k for k in range(gamma + 1)))
