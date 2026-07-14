class MyBigArray:
    def __init__(self, size):
        self.size = size
        self.any_data = None
        self.big_array = {}

    def set_all(self, value):
        self.any_data = value

    def __getitem__(self, index):
        return self.big_array.get(index, self.any_data)

    def __setitem__(self, index, value):
        self.big_array[index] = value
