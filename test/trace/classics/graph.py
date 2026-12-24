from collections import deque


class Node:
    def __init__(self, value, next=None):
        self.value = value
        self.next = next


def bfs(graph, start):
    seen, queue, order = {start}, deque([start]), []
    while queue:
        at = queue.popleft()
        order.append(at)
        for to in graph[at]:
            if to not in seen:
                seen.add(to)
                queue.append(to)
    return order


graph = {"A": ["B", "C"], "B": ["D"], "C": ["D", "E"], "D": ["F"], "E": ["F"], "F": []}
order = bfs(graph, "A")

head = None
for name in reversed(order):
    head = Node(name, head)

grid = [[0] * 4 for _ in range(3)]
grid[1][2] = 5
wrong = [[0] * 3] * 3
wrong[0][1] = 7
print(order, wrong)
