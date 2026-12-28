from collections.abc import Callable

Plan = list[dict]
Tools = dict[str, tuple[set[str], set[str]]]


def problems(plan: Plan, tools: Tools) -> list[str]:
    """Everything that is wrong with a plan and can be seen without running it."""
    found: list[str] = []
    seen: set[str] = set()
    for step in plan:
        name, tool, args = step["id"], step["tool"], step["args"]
        if name in seen:
            found.append(f"{name}: the id is used twice")
        if tool not in tools:
            found.append(f"{name}: there is no tool {tool}")
        else:
            required, optional = tools[tool]
            found += [f"{name}: {x} is missing" for x in sorted(required - set(args))]
            found += [
                f"{name}: {tool} takes no {x}"
                for x in sorted(set(args) - required - optional)
            ]
        for value in args.values():
            if _refers(value) and value[1:] not in seen:
                found.append(f"{name}: {value} is not known yet")
        seen.add(name)
    return found


def execute(
    plan: Plan, tools: Tools, run: Callable[[str, dict], object]
) -> dict[str, object]:
    """The result of each step by its id.

    Nothing is run if anything is wrong with the plan.
    """
    if found := problems(plan, tools):
        raise ValueError("\n".join(found))
    results: dict[str, object] = {}
    for step in plan:
        args = {k: results[v[1:]] if _refers(v) else v for k, v in step["args"].items()}
        results[step["id"]] = run(step["tool"], args)
    return results


def _refers(value: object) -> bool:
    return isinstance(value, str) and value.startswith("$")
