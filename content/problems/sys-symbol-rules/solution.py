Symbol = tuple[str, str, int]
File = tuple[str, list[Symbol]]

RANK = {"T": 3, "D": 3, "B": 3, "C": 2, "W": 1, "V": 1}


def resolve(files: list[File]) -> tuple[dict[str, tuple[str, int]], list[str]]:
    owner: dict[str, tuple[str, int]] = {}
    rank: dict[str, int] = {}
    errors = []
    for file, symbols in files:
        for name, letter, size in symbols:
            new, old = RANK.get(letter, 0), rank.get(name, 0)
            if new == old == 3:
                clash = f"multiple definition of {name}, first in {owner[name][0]}"
                errors.append(f"{file}: {clash}")
            elif new > old or (new == old == 2 and size > owner[name][1]):
                owner[name], rank[name] = (file, size), new
    for file, symbols in files:
        for name, letter, _ in symbols:
            if letter == "U" and name not in owner:
                errors.append(f"{file}: undefined reference to {name}")
    return owner, errors


def overruns(files: list[File]) -> list[tuple[str, str, int, int]]:
    owner, _ = resolve(files)
    return [
        (file, name, size, owner[name][1])
        for file, symbols in files
        for name, letter, size in symbols
        if letter in "CV" and size > owner[name][1]
    ]
