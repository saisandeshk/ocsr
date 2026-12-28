import random
from collections import Counter, defaultdict
from collections.abc import Callable


def clone(examples: list[tuple[int, int]]) -> dict[int, int]:
    """For each place, the action that was seen there most often,
    and the smallest of equally frequent ones."""
    seen = defaultdict(Counter)
    for place, action in examples:
        seen[place][action] += 1
    return {
        place: max(actions, key=lambda a: (actions[a], -a))
        for place, actions in seen.items()
    }


def dagger(
    expert: Callable[[int], int],
    record: Callable[[dict[int, int] | str], list[int]],
    rounds: int,
) -> dict[int, int]:
    """The policy of a student that is corrected by the expert at all places
    that it comes to."""
    examples = [(place, expert(place)) for place in record("expert")]
    policy = clone(examples)
    for _ in range(rounds):
        examples += [(place, expert(place)) for place in record(policy)]
        policy = clone(examples)
    return policy


# Ready to use:
STEPS, EDGE = 200, 4


def expert(place: int) -> int:
    """Back to the middle of the lane."""
    return (place < 0) - (place > 0)


def record(policy: dict[int, int] | str) -> list[int]:
    """The places of one drive.

    It ends in the ditch, 4 away from the middle, or after 200 steps.
    """
    place, places = 0, []
    while len(places) < STEPS and abs(place) < EDGE:
        places.append(place)
        action = expert(place) if policy == "expert" else policy.get(place, 0)
        if policy != "expert" and random.random() < 0.2:
            action = 0
        wind = random.choices([-1, 0, 1], [15, 70, 15])[0]
        place += action + wind
    return places


def crashes(policy: dict[int, int]) -> int:
    """In how many of 1,000 drives the car ends up in the ditch."""
    return sum(len(record(policy)) < STEPS for _ in range(1000))
