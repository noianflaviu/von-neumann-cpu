"""Fundamental digital logic gates and binary adders built from scratch using NAND."""

from typing import Tuple

from src.maths_framework.exceptions import InvalidBitError


def validate_bit(value: object) -> int:
    """Validate that a value is an integer bit (0 or 1), rejecting booleans."""
    if isinstance(value, bool) or not isinstance(value, int) or value not in (0, 1):
        raise InvalidBitError("Bit value must be integer 0 or 1.")
    return value


def gate_nand(a: int, b: int) -> int:
    """Universal NAND gate returning 0 only when both inputs are 1."""
    va, vb = validate_bit(a), validate_bit(b)
    return 0 if (va == 1 and vb == 1) else 1


def gate_not(a: int) -> int:
    """NOT gate constructed from NAND."""
    va = validate_bit(a)
    return gate_nand(va, va)


def gate_and(a: int, b: int) -> int:
    """AND gate constructed from NAND."""
    return gate_not(gate_nand(a, b))


def gate_or(a: int, b: int) -> int:
    """OR gate constructed from NAND via De Morgan's law."""
    return gate_nand(gate_not(a), gate_not(b))


def gate_xor(a: int, b: int) -> int:
    """XOR gate constructed strictly from four NAND gates."""
    t1 = gate_nand(a, b)
    t2 = gate_nand(a, t1)
    t3 = gate_nand(b, t1)
    return gate_nand(t2, t3)


def half_adder(a: int, b: int) -> Tuple[int, int]:
    """Compute (sum_bit, carry_out) for two input bits."""
    return gate_xor(a, b), gate_and(a, b)


def full_adder(a: int, b: int, carry_in: int = 0) -> Tuple[int, int]:
    """Compute (sum_bit, carry_out) for two bits plus an incoming carry bit."""
    s1, c1 = half_adder(a, b)
    s2, c2 = half_adder(s1, carry_in)
    return s2, gate_or(c1, c2)
