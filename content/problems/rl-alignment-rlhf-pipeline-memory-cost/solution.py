Plan = list[dict]


def memory(plan: Plan) -> float:
    """The bytes for all models of a plan."""
    return sum(size(model) for model in plan)


def size(model: dict) -> float:
    if "on" in model:
        return 16 * model["adapter"]
    return (16 if model["trained"] else 2) * model["weights"]


def without(plan: Plan, i: int) -> float:
    """The bytes that are left if the model at place i is not needed
    during the training."""
    if any(model.get("on") == i for model in plan):
        raise ValueError(f"an adapter stands on model {i}")
    return memory(plan) - size(plan[i])


def cheapest(plans: dict[str, Plan]) -> str:
    """The name of the plan that needs the least memory."""
    return min(plans, key=lambda name: memory(plans[name]))
