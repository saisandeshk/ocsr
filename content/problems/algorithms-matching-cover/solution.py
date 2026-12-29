def largest_matching(near: list[list[int]]) -> list[int | None]:
    """For each person their task, or None. As many as possible have one.

    near[i]: the tasks that person i can do.
    """
    holder: dict[int, int] = {}  # task → person

    def place(person: int, asked: set[int]) -> bool:
        """Finds a task for this person, and lets others move for it."""
        for task in near[person]:
            if task not in asked:
                asked.add(task)
                if task not in holder or place(holder[task], asked):
                    holder[task] = person
                    return True
        return False

    for person in range(len(near)):
        place(person, set())
    partner: list[int | None] = [None] * len(near)
    for task, person in holder.items():
        partner[person] = task
    return partner


def smallest_cover(
    near: list[list[int]], partner: list[int | None]
) -> tuple[set[int], set[int]]:
    """(people, tasks): every possible pair has one of them, and there are as many
    of them as there are pairs in this largest matching."""
    holder = {task: person for person, task in enumerate(partner)}
    todo = [person for person, task in enumerate(partner) if task is None]
    people, tasks = set(todo), set()  # everybody and everything that is reached
    while todo:
        for task in near[todo.pop()]:
            if task not in tasks:
                tasks.add(task)
                people.add(holder[task])
                todo.append(holder[task])
    return set(range(len(near))) - people, tasks
