import pytest

from MyStackInt import my_stack_int


def test_new_stack_is_empty():
    stack = my_stack_int.MyStackInt()

    assert stack.stack == []
    assert stack.top == -1


def test_push_adds_item_to_stack():
    stack = my_stack_int.MyStackInt()

    stack.push(10)
    assert stack.stack == [10]
    assert stack.top == 0


def test_push_multiple_items():
    stack = my_stack_int.MyStackInt()

    stack.push(10)
    stack.push(20)
    stack.push(30)

    assert stack.stack == [10, 20, 30]
    assert stack.top == 2


def test_pop_returns_last_pushed_item():
    stack = my_stack_int.MyStackInt()

    stack.push(10)
    stack.push(20)

    result = stack.pop()

    assert result == 20
    assert stack.stack == [10]
    assert stack.top == 0


def test_pop_uses_lifo_order():
    stack = my_stack_int.MyStackInt()

    stack.push(1)
    stack.push(2)
    stack.push(3)

    assert stack.pop() == 3
    assert stack.pop() == 2
    assert stack.pop() == 1


def test_pop_empty_stack_raises_index_error():
    stack = my_stack_int.MyStackInt()

    with pytest.raises(IndexError, match="stack is empty"):
        stack.pop()


def test_max_returns_max_value():
    stack = my_stack_int.MyStackInt()

    stack.push(10)
    stack.push(5)
    stack.push(20)
    stack.push(15)

    assert stack.max() == 20


def test_max_after_popping_non_max_value():
    stack = my_stack_int.MyStackInt()

    stack.push(10)
    stack.push(20)
    stack.push(15)

    assert stack.pop() == 15
    assert stack.max() == 20


def test_max_after_popping_max_value():
    stack = my_stack_int.MyStackInt()

    stack.push(10)
    stack.push(30)
    stack.push(20)

    assert stack.pop() == 20
    assert stack.max() == 30

    assert stack.pop() == 30
    assert stack.max() == 10


def test_max_empty_stack_raises_index_error():
    stack = my_stack_int.MyStackInt()

    with pytest.raises(IndexError, match="stack is empty"):
        stack.max()


def test_max_n_returns_max_value():
    stack = my_stack_int.MyStackInt()

    stack.push(4)
    stack.push(9)
    stack.push(2)

    assert stack.max_n() == 9


def test_max_n_empty_stack_raises_index_error():
    stack = my_stack_int.MyStackInt()

    with pytest.raises(IndexError, match="stack is empty"):
        stack.max_n()


def test_stack_with_negative_numbers():
    stack = my_stack_int.MyStackInt()

    stack.push(-10)
    stack.push(-3)
    stack.push(-20)

    assert stack.max() == -3
    assert stack.pop() == -20
    assert stack.max() == -3


def test_stack_with_duplicate_max_values():
    stack = my_stack_int.MyStackInt()

    stack.push(5)
    stack.push(10)
    stack.push(10)
    stack.push(3)

    assert stack.max() == 10
    assert stack.pop() == 3  #
    assert stack.max() == 10 #
    assert stack.pop() == 10 #
    assert stack.max() == 10 #!
    assert stack.pop() == 10
    assert stack.max() == 5

if __name__ == "__main__":
    pytest.main()
