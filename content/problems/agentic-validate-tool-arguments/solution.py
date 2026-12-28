KINDS = {
    str: "string",
    int: "integer",
    float: "number",
    bool: "boolean",
    list: "array",
    dict: "object",
    type(None): "null",
}


def check_arguments(args: dict, schema: dict[str, dict]) -> list[str]:
    """All problems of the arguments of a tool call, one line each, sorted.

    An empty list means that all is well.
    """
    known = ", ".join(sorted(schema))
    problems = [
        f"{name}: unknown, expected one of {known}"
        for name in args
        if name not in schema
    ]
    for name, rule in schema.items():
        if name not in args:
            if rule.get("required"):
                problems.append(f"{name}: missing")
            continue
        value, want, got = args[name], rule["type"], KINDS[type(args[name])]
        if got != want and (got, want) != ("integer", "number"):
            problems.append(f"{name}: expected {want}, got {got}")
            continue
        if "choices" in rule and value not in rule["choices"]:
            problems.append(
                f"{name}: must be one of {', '.join(map(repr, rule['choices']))}"
            )
        if "min" in rule and value < rule["min"]:
            problems.append(f"{name}: must be at least {rule['min']}")
        if "max" in rule and value > rule["max"]:
            problems.append(f"{name}: must be at most {rule['max']}")
    return sorted(problems)
