class HashTable:
    """Keys with their values, in a list of buckets.

    Each bucket is a list of pairs (key, value).
    """

    def __init__(self, capacity: int = 8):
        """Begins with `capacity` empty buckets."""
        ...

    def put(self, key, value) -> None:
        """Enters the pair or replaces the value of the key.

        Grows when there are more keys than buckets.
        """
        ...

    def get(self, key, default=None):
        """The value of the key, or `default` if it is not there."""
        ...

    def __len__(self) -> int:
        """The number of keys."""
        ...
