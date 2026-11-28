"""Original editorial examples; single-threaded teaching contracts, publication HOLD.

Class bodies preserved from source snapshot code entities. Not a service API.
"""

class TeachingStack:
    def __init__(self):
        self._items = []

    def snapshot(self):
        return list(self._items)

    def push(self, value):
        self._items.append(value)
        return ('OK', None)

    def top(self):
        if not self._items:
            return ('EMPTY', None)
        return ('OK', self._items[-1])

    def pop(self):
        if not self._items:
            return ('EMPTY', None)
        return ('OK', self._items.pop())


from collections import deque

class TeachingQueue:
    """Capacity is fixed at two for this example; reject new items when full."""
    def __init__(self):
        self._items = deque()

    def snapshot(self):
        return list(self._items)

    def enqueue(self, value):
        if len(self._items) == 2:
            return ('FULL', None)
        self._items.append(value)
        return ('OK', None)

    def front(self):
        if not self._items:
            return ('EMPTY', None)
        return ('OK', self._items[0])

    def dequeue(self):
        if not self._items:
            return ('EMPTY', None)
        return ('OK', self._items.popleft())


class TeachingList:
    """Explicit strict indices, distinct from Python list's native conventions."""
    def __init__(self, values):
        self._items = list(values)

    def snapshot(self):
        return list(self._items)

    def get(self, index):
        if type(index) is not int or not 0 <= index < len(self._items):
            return ('INDEX_ERROR', None)
        return ('OK', self._items[index])

    def insert(self, index, value):
        if type(index) is not int or not 0 <= index <= len(self._items):
            return ('INDEX_ERROR', None)
        self._items.insert(index, value)
        return ('OK', None)

    def removeAt(self, index):
        if type(index) is not int or not 0 <= index < len(self._items):
            return ('INDEX_ERROR', None)
        return ('OK', self._items.pop(index))
