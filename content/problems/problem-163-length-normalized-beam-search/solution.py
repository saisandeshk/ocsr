def solve(
    beams: list[tuple[list[int], float]], alpha: float
) -> tuple[list[int], float]:
    """The pair (tokens, score) with the largest score / length ** alpha."""
    if not beams:
        raise ValueError("There are no beams to choose from.")
    if alpha < 0:
        raise ValueError(f"alpha is {alpha}, and it must not be below 0.")

    def order(beam):
        tokens, score = beam
        return -score / max(1, len(tokens)) ** alpha, tokens

    return min(beams, key=order)
