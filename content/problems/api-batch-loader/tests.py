import asyncio

import pytest

from _load import load_solution

mod = load_solution(__file__)
Loader = mod.Loader


class Source:
    """A database that writes down what it is asked."""

    def __init__(self, missing=(), fail=0, wait=0):
        self.trips, self.missing, self.fail, self.wait = [], missing, fail, wait

    async def fetch(self, keys):
        self.trips.append(list(keys))
        for _ in range(self.wait):
            await asyncio.sleep(0)
        if self.fail:
            self.fail -= 1
            raise ConnectionError("gone")
        return {k: f"value {k}" for k in reversed(keys) if k not in self.missing}


def run(main):
    return asyncio.run(asyncio.wait_for(main, 5))


def test_all_questions_of_one_moment_in_one_trip():
    source = Source()

    async def main():
        loader = Loader(source.fetch)
        return await asyncio.gather(*(loader.load(k) for k in (3, 1, 3, 2, 1)))

    assert run(main()) == ["value 3", "value 1", "value 3", "value 2", "value 1"]
    assert source.trips == [[3, 1, 2]]


def test_nothing_is_fetched_before_somebody_asks():
    source = Source()

    async def main():
        Loader(source.fetch)
        await asyncio.sleep(0)

    run(main())
    assert source.trips == []


def test_a_key_that_does_not_exist():
    source = Source(missing={"b"})

    async def main():
        loader = Loader(source.fetch)
        first = await asyncio.gather(loader.load("a"), loader.load("b"))
        return first, await loader.load("b")

    assert run(main()) == (["value a", None], None)
    assert source.trips == [["a", "b"]]


def test_each_key_is_fetched_once_in_a_life():
    source = Source()

    async def main():
        loader = Loader(source.fetch)
        one = await loader.load(1)
        both = await asyncio.gather(loader.load(1), loader.load(2))
        assert both[0] is one
        return await Loader(source.fetch).load(1)

    run(main())
    assert source.trips == [[1], [2], [1]]


def test_new_questions_do_not_wait_for_the_trip_before():
    source = Source(wait=30)

    async def main():
        loader = Loader(source.fetch)
        first = asyncio.create_task(loader.load("a"))
        for _ in range(5):
            await asyncio.sleep(0)
        assert source.trips == [["a"]]
        rest = [asyncio.create_task(loader.load(k)) for k in "bac"]
        for _ in range(5):
            await asyncio.sleep(0)
        assert source.trips == [["a"], ["b", "c"]] and not first.done()
        return await asyncio.gather(first, *rest)

    assert run(main()) == ["value a", "value b", "value a", "value c"]


def test_the_trips_grow_with_the_depth_and_not_with_the_length():
    source = Source()

    async def chain(loader, name):
        for level in range(4):
            await loader.load((level, name))

    async def main():
        loader = Loader(source.fetch)
        await asyncio.gather(*(chain(loader, name) for name in range(50)))

    run(main())
    assert [len(t) for t in source.trips] == [50, 50, 50, 50]


def test_an_error_reaches_all_and_is_forgotten():
    source = Source(fail=1)

    async def main():
        loader = Loader(source.fetch)
        results = await asyncio.gather(
            *(loader.load(k) for k in (1, 2, 1)), return_exceptions=True
        )
        assert [type(r) for r in results] == [ConnectionError] * 3
        return await loader.load(1)

    assert run(main()) == "value 1"
    assert source.trips == [[1, 2], [1]]


def test_one_who_gives_up_does_not_harm_the_others():
    source = Source(wait=10)

    async def main():
        loader = Loader(source.fetch)
        tasks = [asyncio.create_task(loader.load("a")) for _ in range(3)]
        for _ in range(4):
            await asyncio.sleep(0)
        tasks[0].cancel()
        with pytest.raises(asyncio.CancelledError):
            await tasks[0]
        return await asyncio.gather(*tasks[1:])

    assert run(main()) == ["value a", "value a"]
