"""hybrid_sort 的 pytest 测试。"""

import random

import pytest

from hybrid_sort import hybrid_sort


def test_empty_array():
    arr = []
    result = hybrid_sort(arr)
    assert result == []
    assert arr == []


def test_single_element():
    arr = [42]
    result = hybrid_sort(arr)
    assert result == [42]
    assert arr == [42]


def test_already_sorted():
    arr = [1, 2, 3, 4, 5]
    hybrid_sort(arr)
    assert arr == [1, 2, 3, 4, 5]


def test_reverse_sorted():
    arr = [5, 4, 3, 2, 1]
    hybrid_sort(arr)
    assert arr == [1, 2, 3, 4, 5]


def test_duplicates():
    arr = [3, 1, 2, 1, 3, 2, 1]
    hybrid_sort(arr)
    assert arr == [1, 1, 1, 2, 2, 3, 3]


def test_exactly_threshold_length():
    arr = list(range(16, 0, -1))
    hybrid_sort(arr)
    assert arr == list(range(1, 17))


def test_just_above_threshold_length():
    arr = list(range(17, 0, -1))
    hybrid_sort(arr)
    assert arr == list(range(1, 18))


def test_custom_threshold():
    arr = [9, 3, 7, 1, 5, 2, 8, 4, 6, 0]
    hybrid_sort(arr, threshold=8)
    assert arr == [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]


def test_in_place_returns_same_object():
    arr = [4, 1, 3, 2]
    result = hybrid_sort(arr)
    assert result is arr
    assert arr == [1, 2, 3, 4]


def test_large_random_array():
    arr = [random.randint(-1000, 1000) for _ in range(1000)]
    expected = sorted(arr)
    hybrid_sort(arr)
    assert arr == expected


def test_invalid_threshold():
    with pytest.raises(ValueError):
        hybrid_sort([3, 1, 2], threshold=0)
