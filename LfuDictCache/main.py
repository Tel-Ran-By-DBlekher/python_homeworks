from collections import OrderedDict
from typing import Hashable, Generic, Iterator, TypeVar

from sortedcontainers import SortedDict

K = TypeVar("K", bound=Hashable)
V = TypeVar("V")


####################################################################################

class DictCache(OrderedDict[K, V]):
    def __init__(self, maxsize=128):
        super().__init__() # calls constructor of OrderedDict that has all methods for keeping insertion order
        self.maxsize = maxsize
    # The methods __getitem__ and __setitem__ should be overriden
    # Assumption: only following methods should be overriden for making tests from test_dict_cache.py passed
    # Hints as follows:
    # super().__getitem__(key) calls method __getitem__ of OrderedDict
    # super().__setitem__(key, value) calls method __setitem__ of OrderedDict
    # consider using self.move_to_end(key) of OrderedDict for making item with the given key as most recent
    # consider using self.popitem(last=False) for removing least recent (eldest item)

    def __getitem__(self, key) -> V:
        res = super().__getitem__(key)
        self.move_to_end(key)
        return res

    def __setitem__(self, key, value):
        super().__setitem__(key, value)
        self.move_to_end(key)
        if len(self) > self.maxsize:
            self.popitem(last=False)


class LfuDictCache(Generic[K, V]):
    def __init__(self, max_size: int):
        if max_size <= 0:
            raise ValueError("max_size must be > 0")
        self.max_size = max_size
        self._cash: dict[K, tuple[V, int]] = {}
        self._frequency: SortedDict[int, OrderedDict[K, None]] = SortedDict()

    def __getitem__(self, key: K) -> V:
        value, _ = self._cash[key]
        self._increase_frequency(key)
        return value

    def __setitem__(self, key: K, value: V) -> None:
        if key in self._cash:
            old_value, frequency  = self._cash[key]
            if old_value != value:
                self._cash[key] = value, frequency
            self._increase_frequency(key)
            return
        if len(self._cash) >= self.max_size:
            self._remove_unused()
        self._cash[key] = value, 1
        frequency_dict = self._frequency.setdefault(
            1,
            OrderedDict(),
        )
        frequency_dict[key] = None

    def __delitem__(self, key: K) -> None:
        _, frequency = self._cash[key]
        del self._cash[key]
        frequency_dict = self._frequency[frequency]
        del frequency_dict[key]
        if not frequency_dict:
            del self._frequency[frequency]

    def __iter__(self) -> Iterator[K]:
        return iter(self._cash)

    def __len__(self) -> int:
        return len(self._cash)

    def _increase_frequency(self, key: K) -> None:
        value, old_frequency = self._cash[key]
        old_frequency_dict = self._frequency[old_frequency]
        del old_frequency_dict[key]
        if not old_frequency_dict:
            del self._frequency[old_frequency]
        new_frequency = old_frequency + 1
        self._cash[key] = (value, new_frequency)
        new_frequency_dict = self._frequency.setdefault(
            new_frequency,
            OrderedDict(),
        )
        new_frequency_dict[key] = None

    def _remove_unused(self) -> None:
        min_frequency, frequency_dict = self._frequency.peekitem(0)
        unused_key, _ = frequency_dict.popitem(last=False)
        del self._cash[unused_key]
        if not frequency_dict:
            del self._frequency[min_frequency]
