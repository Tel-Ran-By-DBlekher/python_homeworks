class MyStackInt:
    def __init__(self):
        self.stack = []
        self.top = -1
        self.max_stack = None

    def push(self, item):
        self.stack.append(item)
        self.top += 1
        if self.max_stack is None or item > self.max_stack:
            self.max_stack = item

    def pop(self):
        if self.top == -1:
            raise IndexError("stack is empty")
        else:
            self.top -= 1
            popped_item = self.stack.pop()
            if popped_item == self.max_stack:
                if self.stack:
                    self.max_stack = max(self.stack)
                else:
                    self.max_stack = None
            return popped_item

    def max(self):
        if self.top == -1:
            raise IndexError("stack is empty")
        else:
            return self.max_stack

    def max_n(self):
        if self.top == -1:
            raise IndexError("stack is empty")
        else:
            return max(self.stack)