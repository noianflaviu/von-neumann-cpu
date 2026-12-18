"""16-bit Von Neumann Instruction Set Architecture (ISA) encoder, decoder, and validators."""

from src.maths_framework.binary_word import BinaryWord
from src.services.models import (
    ADDR_OPCODES,
    IMM_OPCODES,
    MEMORY_SIZE,
    MNEMONIC_TO_OPCODE,
    NO_OPERAND_OPCODES,
    OPCODE_TO_MNEMONIC,
    CpuValidationError,
    DecodedInstruction,
)


def validate_address(address: object) -> int:
    """Validate a RAM address within [0, 255]."""
    if isinstance(address, bool) or not isinstance(address, int) or not (0 <= address < MEMORY_SIZE):
        raise CpuValidationError(f"Memory address must be an integer in [0, {MEMORY_SIZE - 1}].")
    return address


def validate_immediate(value: object) -> int:
    """Validate a signed 12-bit immediate literal within [-2048, 2047]."""
    if isinstance(value, bool) or not isinstance(value, int) or not (-2048 <= value <= 2047):
        raise CpuValidationError("Immediate operand must be an integer in [-2048, 2047].")
    return value


def validate_shift(count: object) -> int:
    """Validate a logical bit-shift count within [0, 16]."""
    if isinstance(count, bool) or not isinstance(count, int) or not (0 <= count <= 16):
        raise CpuValidationError("Shift count must be an integer in [0, 16].")
    return count


def encode_instruction(mnemonic: str, operand: int = 0) -> BinaryWord:
    """Encode an instruction mnemonic and operand into a 16-bit BinaryWord (0xOXXX)."""
    if not isinstance(mnemonic, str):
        raise CpuValidationError("Instruction mnemonic must be a string.")
    code = mnemonic.strip().upper()
    if code not in MNEMONIC_TO_OPCODE:
        raise CpuValidationError(f"Unknown instruction mnemonic: '{mnemonic}'.")

    opcode = MNEMONIC_TO_OPCODE[code]
    if code in NO_OPERAND_OPCODES:
        if isinstance(operand, bool) or not isinstance(operand, int) or operand != 0:
            raise CpuValidationError(f"Instruction '{code}' does not accept an operand.")
        op_bits = 0
    elif code in ADDR_OPCODES:
        op_bits = validate_address(operand)
    elif code in IMM_OPCODES:
        op_bits = validate_immediate(operand) & 0x0FFF
    else:
        op_bits = validate_shift(operand)

    return BinaryWord.from_unsigned((opcode << 12) | op_bits)


def decode_instruction(word: BinaryWord) -> DecodedInstruction:
    """Decode a 16-bit BinaryWord into its opcode, mnemonic, and operand."""
    if not isinstance(word, BinaryWord):
        raise CpuValidationError("word must be a BinaryWord instance.")
    raw = word.to_unsigned()
    opcode = (raw >> 12) & 0xF
    mnemonic = OPCODE_TO_MNEMONIC[opcode]
    raw_op = raw & 0x0FFF
    if mnemonic == "LDI":
        operand = raw_op - 4096 if raw_op >= 2048 else raw_op
    else:
        operand = raw_op
    return DecodedInstruction(raw_word=word, opcode=opcode, mnemonic=mnemonic, operand=operand)
