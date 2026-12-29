from _load import load_solution

Clause = tuple[int, ...]


def implied(clauses: list[Clause], clause: Clause) -> bool:
    """returns: whether assuming that clause is false leads to a contradiction"""
    ...


def is_proof(clauses: list[Clause], proof: list[Clause]) -> bool:
    """returns: whether proof shows, step by step, that clauses have no solution"""
    ...


def solve(clauses: list[Clause]) -> tuple[str, dict[int, bool] | list[Clause]]:
    """returns: "sat" and values for the variables, or "unsat" and a proof"""
    ...


# Ready to use:


def propagate(
    clauses: list[Clause], known: dict[int, bool]
) -> tuple[list[Clause], dict[int, bool]] | None:
    """returns: what is left of the clauses and all that is known, None if it fails"""
    return load_solution("verify-dpll").propagate(clauses, known)
