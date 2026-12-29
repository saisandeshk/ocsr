from collections.abc import Set

Tables = dict[str, float]
Joins = dict[tuple[str, str], float]
Plan = str | tuple["Plan", "Plan"]


def rows(tables: Tables, joins: Joins, group: Set[str]) -> float:
    """returns: the estimated number of rows of these tables, once joined"""
    ...


def price(tables: Tables, joins: Joins, plan: Plan) -> float:
    """returns: the rows of all results that this plan builds"""
    ...


def best_plan(
    tables: Tables, joins: Joins, left_deep: bool = False
) -> tuple[float, Plan]:
    """returns: the cost of a cheapest plan for all tables, and the plan"""
    ...
