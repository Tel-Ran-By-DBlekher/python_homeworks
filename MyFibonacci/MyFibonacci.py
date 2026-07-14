class FibonacciIterator:
    def __init__(self,size):
        self.size = size
        self.fn2 = 0
        self.fn1 = 1
        self.fn = 0
        self.n = 0

    def __iter__(self):
        while self.n < self.size :
            yield self.fn
            self.fn2 = self.fn1
            self.fn1 = self.fn
            self.fn = self.fn2 + self.fn1
            self.n += 1

fib_series1  = FibonacciIterator(100)

#print(list(fib_series1))
for i in fib_series1:
    print(i)

check_data = (1 + 5**(1/2))/2

print(fib_series1.fn/fib_series1.fn1)
print(check_data)