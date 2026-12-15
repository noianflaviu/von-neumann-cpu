"""Unit tests for fundamental NAND-derived logic gates and binary adders."""

import pytest

from src.maths_framework.exceptions import InvalidBitError
from src.maths_framework.logic_gates import (
    full_adder,
    gate_and,
    gate_nand,
    gate_not,
    gate_or,
    gate_xor,
    half_adder,
    validate_bit,
)


def test_validate_bit():
    assert validate_bit(0) == 0
    assert validate_bit(1) == 1
    for bad in (True, False, -1, 2, "0", 1.0):
        with pytest.raises(InvalidBitError):
            validate_bit(bad)


def test_logic_gate_truth_tables():
    assert [gate_not(a) for a in (0, 1)] == [1, 0]
    pairs = [(0, 0), (0, 1), (1, 0), (1, 1)]
    assert [gate_nand(a, b) for a, b in pairs] == [1, 1, 1, 0]
    assert [gate_and(a, b) for a, b in pairs] == [0, 0, 0, 1]
    assert [gate_or(a, b) for a, b in pairs] == [0, 1, 1, 1]
    assert [gate_xor(a, b) for a, b in pairs] == [0, 1, 1, 0]


def test_half_and_full_adders():
    assert half_adder(0, 0) == (0, 0)
    assert half_adder(0, 1) == (1, 0)
    assert half_adder(1, 0) == (1, 0)
    assert half_adder(1, 1) == (0, 1)

    for a in (0, 1):
        for b in (0, 1):
            for cin in (0, 1):
                s, cout = full_adder(a, b, cin)
                assert s + 2 * cout == a + b + cin
