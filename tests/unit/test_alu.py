"""Unit tests for the 16-bit gate-level ALU16."""

import pytest

from src.maths_framework.alu import ALU16
from src.maths_framework.binary_word import BinaryWord
from src.maths_framework.exceptions import InvalidAluOpError, InvalidWordError


def test_bitwise_operations_and_operand_validation():
    a = BinaryWord.from_hex_str("0x0F0F")
    b = BinaryWord.from_hex_str("0x00FF")

    res_and, f_and = ALU16.bitwise_and(a, b)
    assert res_and.to_hex_str() == "0x000F" and f_and.zero is False
    res_or, _ = ALU16.bitwise_or(a, b)
    assert res_or.to_hex_str() == "0x0FFF"
    res_xor, _ = ALU16.bitwise_xor(a, b)
    assert res_xor.to_hex_str() == "0x0FF0"
    res_not, f_not = ALU16.bitwise_not(BinaryWord.from_unsigned(0))
    assert res_not.to_hex_str() == "0xFFFF" and f_not.negative is True

    with pytest.raises(InvalidWordError):
        ALU16.bitwise_not("bad")  # type: ignore[arg-type]


def test_add_subtract_negate_and_flags():
    w10 = BinaryWord.from_signed(10)
    w3 = BinaryWord.from_signed(3)

    s, f = ALU16.add(w10, w3)
    assert s.to_signed() == 13 and not f.carry and not f.overflow and not f.zero

    # Positive signed overflow: 32767 + 1 = -32768
    ov, f_ov = ALU16.add(BinaryWord.from_signed(32767), BinaryWord.from_signed(1))
    assert ov.to_signed() == -32768 and f_ov.overflow is True and f_ov.negative is True

    # Unsigned carry wrap: 0xFFFF + 1 = 0x0000
    wrap, f_wrap = ALU16.add(BinaryWord.from_hex_str("0xFFFF"), BinaryWord.from_unsigned(1))
    assert wrap.is_zero() is True and f_wrap.zero is True and f_wrap.carry is True

    neg, _ = ALU16.negate(w10)
    assert neg.to_signed() == -10

    diff, f_diff = ALU16.subtract(w10, w3)
    assert diff.to_signed() == 7 and f_diff.overflow is False

    # Subtract signed overflow: -32768 - 1 = 32767
    sub_ov, f_sub_ov = ALU16.subtract(BinaryWord.from_signed(-32768), BinaryWord.from_signed(1))
    assert sub_ov.to_signed() == 32767 and f_sub_ov.overflow is True


def test_shifts_and_execute_dispatch():
    w = BinaryWord.from_hex_str("0x8001")
    assert ALU16.shift_left(w, 0)[0] == w
    sl, f_sl = ALU16.shift_left(w, 1)
    assert sl.to_hex_str() == "0x0002" and f_sl.carry is True

    assert ALU16.shift_right(w, 0)[0] == w
    sr, f_sr = ALU16.shift_right(w, 1)
    assert sr.to_hex_str() == "0x4000" and f_sr.carry is True

    for bad_pos in (True, -1, 17, "1"):
        with pytest.raises(InvalidAluOpError):
            ALU16.shift_left(w, bad_pos)  # type: ignore[arg-type]
        with pytest.raises(InvalidAluOpError):
            ALU16.shift_right(w, bad_pos)  # type: ignore[arg-type]

    a = BinaryWord.from_unsigned(6)
    b = BinaryWord.from_unsigned(2)
    assert ALU16.execute("ADD", a, b)[0].to_unsigned() == 8
    assert ALU16.execute("SUB", a, b)[0].to_unsigned() == 4
    assert ALU16.execute("AND", a, b)[0].to_unsigned() == 2
    assert ALU16.execute("OR", a, b)[0].to_unsigned() == 6
    assert ALU16.execute("XOR", a, b)[0].to_unsigned() == 4
    assert ALU16.execute("NOT", BinaryWord.from_unsigned(0))[0].to_hex_str() == "0xFFFF"
    assert ALU16.execute("NEG", a)[0].to_signed() == -6
    assert ALU16.execute("SHL", a, b)[0].to_unsigned() == 24
    assert ALU16.execute("SHR", a, b)[0].to_unsigned() == 1

    with pytest.raises(InvalidAluOpError):
        ALU16.execute(123, a)  # type: ignore[arg-type]
    with pytest.raises(InvalidAluOpError):
        ALU16.execute("MUL", a, b)
