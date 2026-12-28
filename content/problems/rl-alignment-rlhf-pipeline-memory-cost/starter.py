Plan = list[dict]


def memory(plan: Plan) -> float:
    """The bytes for all models of a plan."""
    ...


def without(plan: Plan, i: int) -> float:
    """The bytes that are left if the model at place i is not needed
    during the training."""
    ...


def cheapest(plans: dict[str, Plan]) -> str:
    """The name of the plan that needs the least memory."""
    ...
