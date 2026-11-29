class RoaringBitmap:
    def __init__(self):
        self._container = set()

    def add(self, value):
        self._container.add(value)

    def contains(self, value):
        return value in self._container

    def size(self):
        return len(self._container)