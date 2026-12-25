from dataclasses import dataclass, field


@dataclass
class Order:
    name: str
    prices: list[float] = field(default_factory=list)

    def total(self) -> float:
        return sum(self.prices)


class Till:
    def __init__(self):
        self.coins = [1, 2]
        self.open = False


def countdown(n):
    while n > 0:
        yield n
        n -= 1


def parse(text):
    try:
        return int(text)
    except ValueError:
        return None


def main():
    orders = [Order("ada", [1.5, 2.5]), Order("alan")]
    by_name = {o.name: o for o in orders}
    seen = []
    till = Till()
    for n in countdown(3):
        seen.append(n)
    bad = parse("twelve")
    big = list(range(5000))
    average = sum(o.total() for o in orders) / len(orders)
    print(average, seen, bad, len(big), len(by_name))
    return orders[len(seen)].name


if __name__ == "__main__":
    main()
