from collections import deque


class OrderQueue:

    def __init__(self):
        self.queue = deque()

    def enqueue(self, order):
        self.queue.append(order)

    def dequeue(self):
        if self.is_empty():
            return None

        return self.queue.popleft()

    def peek(self):
        if self.is_empty():
            return None

        return self.queue[0]

    def is_empty(self):
        return len(self.queue) == 0

    def size(self):
        return len(self.queue)