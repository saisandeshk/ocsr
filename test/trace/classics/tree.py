class Tree:
    def __init__(self, key):
        self.key = key
        self.left = None
        self.right = None


def insert(t, key):
    if t is None:
        return Tree(key)
    if key < t.key:
        t.left = insert(t.left, key)
    else:
        t.right = insert(t.right, key)
    return t


def height(t):
    return 0 if t is None else 1 + max(height(t.left), height(t.right))


root = None
for key in [5, 2, 8, 1, 3, 9]:
    root = insert(root, key)
print(height(root))
