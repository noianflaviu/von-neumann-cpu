"""Unit tests for the 16-bit BinaryWord class."""

import pytest

from src.maths_framework.binary_word import BinaryWord
from src.maths_framework.exceptions import InvalidBitError, InvalidWordError


def test_init_bit_access_and_repr():
    w = BinaryWord.from_unsigned(5)
    assert len(w.bits) == 16
    assert w.bit_at(15) == 1
    assert w.bit_at(13) == 1
    assert w.bit_at(0) == 0
    assert w.to_unsigned() == 5
    assert w.to_signed() == 5
    assert w.to_hex_str() == "0x0005"
    assert w.to_binary_str() == "0000000000000101"
    assert w.to_binary_str(grouped=True) == "0000 0000 0000 0101"
    assert w.is_zero() is False
    assert w.is_negative() is False
    assert w == BinaryWord.from_unsigned(5)
    assert (w == "0x0005") is False
    assert repr(w) == "BinaryWord(0x0005)"

    with pytest.raises(InvalidWordError):
        BinaryWord("0" * 16)  # type: ignore[arg-type]
    with pytest.raises(InvalidWordError):
        BinaryWord([0, 1])
    with pytest.raises(InvalidBitError):
        BinaryWord([2] + [0] * 15)
    with pytest.raises(InvalidWordError):
        w.bit_at(True)
    with pytest.raises(InvalidWordError):
        w.bit_at(16)
    with pytest.raises(InvalidWordError):
        w.to_binary_str(grouped="yes")  # type: ignore[arg-type]


def test_signed_and_unsigned_conversions():
    zero = BinaryWord.from_unsigned(0)
    assert zero.is_zero() is True

    neg_one = BinaryWord.from_signed(-1)
    assert neg_one.to_unsigned() == 65535
    assert neg_one.to_signed() == -1
    assert neg_one.is_negative() is True
    assert neg_one.to_hex_str() == "0xFFFF"

    min_s = BinaryWord.from_signed(-32768)
    assert min_s.to_signed() == -32768
    assert BinaryWord.from_signed(32767).to_signed() == 32767

    for bad_u in (True, "5", -1, 65536):
        with pytest.raises(InvalidWordError):
            BinaryWord.from_unsigned(bad_u)  # type: ignore[arg-type]
    for bad_s in (False, 1.5, -32769, 32768):
        with pytest.raises(InvalidWordError):
            BinaryWord.from_signed(bad_s)  # type: ignore[arg-type]


def test_binary_and_hex_string_parsing():
    assert BinaryWord.from_binary_str("0b0000_0000_0000_1010").to_unsigned() == 10
    assert BinaryWord.from_binary_str("0000 0000 0000 1111").to_unsigned() == 15
    assert BinaryWord.from_hex_str("0x00FF").to_unsigned() == 255
    assert BinaryWord.from_hex_str("0010").to_unsigned() == 16

    for bad_b in (123, "0101", "0" * 15 + "2"):
        with pytest.raises(InvalidWordError):
            BinaryWord.from_binary_str(bad_b)  # type: ignore[arg-type]
    for bad_h in (255, "   ", "0x", "-0x1", "0xZZ", "0x10000"):
        with pytest.raises(InvalidWordError):
            BinaryWord.from_hex_str(bad_h)  # type: ignore[arg-type]
