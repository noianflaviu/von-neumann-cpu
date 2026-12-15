"""Immutable 16-bit binary word supporting unsigned, two's complement, and hex forms."""

from typing import Sequence, Tuple

from src.maths_framework.exceptions import InvalidWordError
from src.maths_framework.logic_gates import validate_bit

WORD_BITS = 16
UNSIGNED_MAX = (1 << WORD_BITS) - 1
SIGNED_MIN = -(1 << (WORD_BITS - 1))
SIGNED_MAX = (1 << (WORD_BITS - 1)) - 1


class BinaryWord:
    """Immutable 16-bit binary register/memory word (MSB at index 0, LSB at index 15)."""

    def __init__(self, bits: Sequence[int]) -> None:
        """Initialize a 16-bit word from a sequence of 16 validated binary bits."""
        if not isinstance(bits, (list, tuple)) or len(bits) != WORD_BITS:
            raise InvalidWordError(f"BinaryWord requires a list or tuple of {WORD_BITS} bits.")
        self._bits: Tuple[int, ...] = tuple(validate_bit(b) for b in bits)

    @property
    def bits(self) -> Tuple[int, ...]:
        """Return the immutable tuple of 16 bits (MSB first)."""
        return self._bits

    def bit_at(self, index: int) -> int:
        """Return the bit at MSB-first position index (0..15)."""
        if isinstance(index, bool) or not isinstance(index, int) or not (0 <= index < WORD_BITS):
            raise InvalidWordError(f"Bit index must be an integer between 0 and {WORD_BITS - 1}.")
        return self._bits[index]

    @classmethod
    def from_unsigned(cls, value: int) -> "BinaryWord":
        """Build a 16-bit word from an unsigned integer in [0, 65535]."""
        if isinstance(value, bool) or not isinstance(value, int):
            raise InvalidWordError("Unsigned value must be an integer.")
        if not (0 <= value <= UNSIGNED_MAX):
            raise InvalidWordError(f"Unsigned value must be between 0 and {UNSIGNED_MAX}.")
        bits = [0] * WORD_BITS
        rem = value
        for i in range(WORD_BITS - 1, -1, -1):
            rem, bits[i] = divmod(rem, 2)
        return cls(bits)

    @classmethod
    def from_signed(cls, value: int) -> "BinaryWord":
        """Build a 16-bit two's complement word from a signed integer in [-32768, 32767]."""
        if isinstance(value, bool) or not isinstance(value, int):
            raise InvalidWordError("Signed value must be an integer.")
        if not (SIGNED_MIN <= value <= SIGNED_MAX):
            raise InvalidWordError(f"Signed value must be between {SIGNED_MIN} and {SIGNED_MAX}.")
        unsigned = (1 << WORD_BITS) + value if value < 0 else value
        return cls.from_unsigned(unsigned)

    @classmethod
    def from_binary_str(cls, text: str) -> "BinaryWord":
        """Parse a 16-bit binary string (ignoring spaces, underscores, and optional 0b prefix)."""
        if not isinstance(text, str):
            raise InvalidWordError("Binary string must be a str.")
        cleaned = text.strip().replace("_", "").replace(" ", "")
        if cleaned.lower().startswith("0b"):
            cleaned = cleaned[2:]
        if len(cleaned) != WORD_BITS or any(ch not in ("0", "1") for ch in cleaned):
            raise InvalidWordError(f"Binary string must contain exactly {WORD_BITS} bits (0 or 1).")
        return cls([int(ch) for ch in cleaned])

    @classmethod
    def from_hex_str(cls, text: str) -> "BinaryWord":
        """Parse a 16-bit unsigned hexadecimal string (with optional 0x prefix)."""
        if not isinstance(text, str):
            raise InvalidWordError("Hex string must be a str.")
        cleaned = text.strip().replace("_", "")
        if cleaned.lower().startswith("0x"):
            cleaned = cleaned[2:]
        if not cleaned or cleaned.startswith(("+", "-")):
            raise InvalidWordError("Hex string must contain unsigned hex digits.")
        try:
            value = int(cleaned, 16)
        except ValueError as exc:
            raise InvalidWordError(f"Invalid hexadecimal string: '{text}'.") from exc
        return cls.from_unsigned(value)

    def to_unsigned(self) -> int:
        """Convert the 16-bit word to its unsigned integer value."""
        total = 0
        for bit in self._bits:
            total = total * 2 + bit
        return total

    def to_signed(self) -> int:
        """Convert the 16-bit word to its signed two's complement integer value."""
        unsigned = self.to_unsigned()
        return unsigned - (1 << WORD_BITS) if self._bits[0] == 1 else unsigned

    def to_binary_str(self, grouped: bool = False) -> str:
        """Return the 16-bit binary string, optionally grouped in 4-bit nibbles."""
        if not isinstance(grouped, bool):
            raise InvalidWordError("grouped must be a boolean.")
        raw = "".join(str(b) for b in self._bits)
        if grouped:
            return " ".join(raw[i : i + 4] for i in range(0, WORD_BITS, 4))
        return raw

    def to_hex_str(self) -> str:
        """Return the zero-padded 4-digit uppercase hexadecimal string (e.g., 0x00FF)."""
        return f"0x{self.to_unsigned():04X}"

    def is_zero(self) -> bool:
        """Return True if all 16 bits are zero."""
        return all(b == 0 for b in self._bits)

    def is_negative(self) -> bool:
        """Return True if the sign bit (MSB) is 1."""
        return self._bits[0] == 1

    def __eq__(self, other: object) -> bool:
        """Compare two BinaryWord instances bit-by-bit."""
        return isinstance(other, BinaryWord) and self._bits == other._bits

    def __repr__(self) -> str:
        """Return an unambiguous developer representation."""
        return f"BinaryWord({self.to_hex_str()})"
