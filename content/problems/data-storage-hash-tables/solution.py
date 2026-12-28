class HashTable:
    """Keys with their values, in a list of buckets.

    Each bucket is a list of pairs (key, value).
    """

    def __init__(self, capacity: int = 8):
        """Begins with `capacity` empty buckets."""
        self.capacity = capacity
        self.buckets = [[] for _ in range(capacity)]
        self.size = 0

    def bucket(self, key) -> list:
        return self.buckets[hash(key) % self.capacity]

    def put(self, key, value) -> None:
        """Enters the pair or replaces the value of the key.

        Grows when there are more keys than buckets.
        """
        bucket = self.bucket(key)
        for i, (other, _) in enumerate(bucket):
            if other == key:
                bucket[i] = (key, value)
                return
        bucket.append((key, value))
        self.size += 1
        if self.size > self.capacity:
            self.grow()

    def grow(self) -> None:
        pairs = [pair for bucket in self.buckets for pair in bucket]
        self.capacity *= 2
        self.buckets = [[] for _ in range(self.capacity)]
        for key, value in pairs:
            self.bucket(key).append((key, value))

    def get(self, key, default=None):
        """The value of the key, or `default` if it is not there."""
        for other, value in self.bucket(key):
            if other == key:
                return value
        return default

    def __len__(self) -> int:
        """The number of keys."""
        return self.size
