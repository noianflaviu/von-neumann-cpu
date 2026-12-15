"""16-bit Arithmetic Logic Unit (ALU) built from gate-level full adders."""

from dataclasses import dataclass
from typing import Optional, Tuple

from src.maths_framework.binary_word import WORD_BITS, BinaryWord
from src.maths_framework.exceptions import InvalidAluOpError, InvalidWordError
from src.maths_framework.logic_gates import (
    full_adder,
    gate_and,
    gate_not,
    gate_or,
    gate_xor,
)


@dataclass(frozen=True)
class ALUFlags:
    """Processor status flags produced by an ALU operation."""

    zero: bool
    negative: bool
    carry: bool
    overflow: bool


class ALU16:
    """Stateless 16-bit ALU performing arithmetic, bitwise logic, and shifts via gates."""

    @staticmethod
    def _ensure_word(value: object, name: str) -> BinaryWord:
        """Validate that an operand is a BinaryWord instance."""
        if not isinstance(value, BinaryWord):
            raise InvalidWordError(f"{name} must be a BinaryWord instance.")
        return value

    @staticmethod
    def _build_flags(
        result: BinaryWord, carry: bool = False, overflow: bool = False
    ) -> ALUFlags:
        """Construct ALU status flags for a result word."""
        return ALUFlags(
            zero=result.is_zero(),
            negative=result.is_negative(),
            carry=carry,
            overflow=overflow,
        )

    @classmethod
    def bitwise_not(cls, a: BinaryWord) -> Tuple[BinaryWord, ALUFlags]:
        """Compute bitwise NOT using gate_not on every bit."""
        va = cls._ensure_word(a, "a")
        res = BinaryWord([gate_not(b) for b in va.bits])
        return res, cls._build_flags(res)

    @classmethod
    def bitwise_and(cls, a: BinaryWord, b: BinaryWord) -> Tuple[BinaryWord, ALUFlags]:
        """Compute bitwise AND using gate_and on every bit pair."""
        va, vb = cls._ensure_word(a, "a"), cls._ensure_word(b, "b")
        res = BinaryWord([gate_and(x, y) for x, y in zip(va.bits, vb.bits)])
        return res, cls._build_flags(res)

    @classmethod
    def bitwise_or(cls, a: BinaryWord, b: BinaryWord) -> Tuple[BinaryWord, ALUFlags]:
        """Compute bitwise OR using gate_or on every bit pair."""
        va, vb = cls._ensure_word(a, "a"), cls._ensure_word(b, "b")
        res = BinaryWord([gate_or(x, y) for x, y in zip(va.bits, vb.bits)])
        return res, cls._build_flags(res)

    @classmethod
    def bitwise_xor(cls, a: BinaryWord, b: BinaryWord) -> Tuple[BinaryWord, ALUFlags]:
        """Compute bitwise XOR using gate_xor on every bit pair."""
        va, vb = cls._ensure_word(a, "a"), cls._ensure_word(b, "b")
        res = BinaryWord([gate_xor(x, y) for x, y in zip(va.bits, vb.bits)])
        return res, cls._build_flags(res)

    @classmethod
    def add(cls, a: BinaryWord, b: BinaryWord) -> Tuple[BinaryWord, ALUFlags]:
        """Add two 16-bit words using a 16-stage ripple-carry full adder."""
        va, vb = cls._ensure_word(a, "a"), cls._ensure_word(b, "b")
        out = [0] * WORD_BITS
        carry = 0
        for i in range(WORD_BITS - 1, -1, -1):
            out[i], carry = full_adder(va.bits[i], vb.bits[i], carry)
        res = BinaryWord(out)
        sign_a, sign_b, sign_r = va.bits[0], vb.bits[0], res.bits[0]
        overflow = (sign_a == sign_b) and (sign_r != sign_a)
        return res, cls._build_flags(res, carry=bool(carry), overflow=overflow)

    @classmethod
    def negate(cls, a: BinaryWord) -> Tuple[BinaryWord, ALUFlags]:
        """Compute two's complement negation (~a + 1)."""
        inv, _ = cls.bitwise_not(a)
        return cls.add(inv, BinaryWord.from_unsigned(1))

    @classmethod
    def subtract(cls, a: BinaryWord, b: BinaryWord) -> Tuple[BinaryWord, ALUFlags]:
        """Compute a - b via single-pass two's complement addition (a + ~b + 1)."""
        va, vb = cls._ensure_word(a, "a"), cls._ensure_word(b, "b")
        inv_b, _ = cls.bitwise_not(vb)
        out = [0] * WORD_BITS
        carry = 1
        for i in range(WORD_BITS - 1, -1, -1):
            out[i], carry = full_adder(va.bits[i], inv_b.bits[i], carry)
        res = BinaryWord(out)
        sign_a, sign_b, sign_r = va.bits[0], vb.bits[0], res.bits[0]
        overflow = (sign_a != sign_b) and (sign_r != sign_a)
        return res, cls._build_flags(res, carry=bool(carry), overflow=overflow)

    @classmethod
    def shift_left(cls, a: BinaryWord, positions: int = 1) -> Tuple[BinaryWord, ALUFlags]:
        """Perform a logical left shift by positions bits (0..16)."""
        va = cls._ensure_word(a, "a")
        if isinstance(positions, bool) or not isinstance(positions, int) or not (0 <= positions <= WORD_BITS):
            raise InvalidAluOpError(f"Shift positions must be an integer between 0 and {WORD_BITS}.")
        if positions == 0:
            return va, cls._build_flags(va)
        carry_out = bool(va.bits[positions - 1])
        res = BinaryWord(list(va.bits[positions:]) + [0] * positions)
        return res, cls._build_flags(res, carry=carry_out)

    @classmethod
    def shift_right(cls, a: BinaryWord, positions: int = 1) -> Tuple[BinaryWord, ALUFlags]:
        """Perform a logical right shift by positions bits (0..16)."""
        va = cls._ensure_word(a, "a")
        if isinstance(positions, bool) or not isinstance(positions, int) or not (0 <= positions <= WORD_BITS):
            raise InvalidAluOpError(f"Shift positions must be an integer between 0 and {WORD_BITS}.")
        if positions == 0:
            return va, cls._build_flags(va)
        carry_out = bool(va.bits[WORD_BITS - positions])
        res = BinaryWord([0] * positions + list(va.bits[: WORD_BITS - positions]))
        return res, cls._build_flags(res, carry=carry_out)

    @classmethod
    def execute(
        cls, op: str, a: BinaryWord, b: Optional[BinaryWord] = None
    ) -> Tuple[BinaryWord, ALUFlags]:
        """Dispatch an ALU operation by mnemonic (ADD, SUB, AND, OR, XOR, NOT, NEG, SHL, SHR)."""
        if not isinstance(op, str):
            raise InvalidAluOpError("ALU operation must be a string.")
        code = op.strip().upper()
        rhs = BinaryWord.from_unsigned(0) if b is None else b
        if code == "ADD":
            return cls.add(a, rhs)
        if code == "SUB":
            return cls.subtract(a, rhs)
        if code == "AND":
            return cls.bitwise_and(a, rhs)
        if code == "OR":
            return cls.bitwise_or(a, rhs)
        if code == "XOR":
            return cls.bitwise_xor(a, rhs)
        if code == "NOT":
            return cls.bitwise_not(a)
        if code == "NEG":
            return cls.negate(a)
        if code == "SHL":
            return cls.shift_left(a, rhs.to_unsigned())
        if code == "SHR":
            return cls.shift_right(a, rhs.to_unsigned())
        raise InvalidAluOpError(f"Unsupported ALU operation: '{op}'.")
