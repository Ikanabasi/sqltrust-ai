import pytest

from src.execution.result_comparator import (
    normalize_result,
    result_fingerprint
)


@pytest.mark.parametrize(
    "rows_a, rows_b, expected",
    [
        # Test 1: Different row ordering
        ([(10,), (20,)], [(20,), (10,)], True),

        # Test 2: Duplicate rows
        ([(10,), (10,)], [(10,)], False),

        # Test 3: Different column ordering
        ([(10, 20)], [(20, 10)], False),

        # Test 4: Equivalent numeric values
        ([(4500,)], [(4500.0,)], True),

        # Test 5: NULL versus zero
        ([(None,)], [(0,)], False),

        # Test 6: Number versus text
        ([(10,)], [("10",)], False),

        # Test 7: Empty results
        ([], [], True)
    ]
)
def test_result_matching(rows_a, rows_b, expected):

    width = len(rows_a[0]) if rows_a else 1

    a = normalize_result(rows_a, width)
    b = normalize_result(rows_b, width)

    assert (a == b) == expected


# Test 8: Empty results with different column counts

def test_empty_column_count():

    assert normalize_result([], 1) != normalize_result([], 2)


# Test 9: Fingerprint independence from row ordering

def test_fingerprint_order_independence():

    a = result_fingerprint([(10,), (20,)], 1)
    b = result_fingerprint([(20,), (10,)], 1)

    assert a == b