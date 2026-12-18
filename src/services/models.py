"""Domain models, ISA constants, and service exceptions for the Von Neumann CPU."""

from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from src.maths_framework.alu import ALUFlags
from src.maths_framework.binary_word import BinaryWord

MEMORY_SIZE = 256

OPCODE_TO_MNEMONIC: Dict[int, str] = {
    0x0: "NOP",
    0x1: "LDA",
    0x2: "STA",
    0x3: "LDI",
    0x4: "ADD",
    0x5: "SUB",
    0x6: "AND",
    0x7: "OR",
    0x8: "XOR",
    0x9: "NOT",
    0xA: "SHL",
    0xB: "SHR",
    0xC: "JMP",
    0xD: "JZ",
    0xE: "JN",
    0xF: "HLT",
}

MNEMONIC_TO_OPCODE: Dict[str, int] = {m: op for op, m in OPCODE_TO_MNEMONIC.items()}
NO_OPERAND_OPCODES = frozenset({"NOP", "NOT", "HLT"})
ADDR_OPCODES = frozenset({"LDA", "STA", "ADD", "SUB", "AND", "OR", "XOR", "JMP", "JZ", "JN"})
IMM_OPCODES = frozenset({"LDI"})
SHIFT_OPCODES = frozenset({"SHL", "SHR"})


class CpuServiceError(Exception):
    """Base exception for Von Neumann CPU service-layer errors."""


class CpuValidationError(CpuServiceError, ValueError):
    """Raised when an instruction, address, immediate, or runtime parameter is invalid."""


class AssemblyError(CpuServiceError, ValueError):
    """Raised when assembly source code contains syntax, label, or operand errors."""


class CpuRuntimeError(CpuServiceError, RuntimeError):
    """Raised when CPU execution cannot proceed (e.g., halted state or cycle limit)."""


@dataclass(frozen=True)
class DecodedInstruction:
    """Decoded 16-bit Von Neumann instruction (4-bit opcode + 12-bit operand)."""

    raw_word: BinaryWord
    opcode: int
    mnemonic: str
    operand: int


@dataclass(frozen=True)
class AssembledProgram:
    """Output of the two-pass assembler containing machine words and debug metadata."""

    words: Tuple[BinaryWord, ...]
    source_map: Dict[int, str]
    labels: Dict[str, int]


@dataclass(frozen=True)
class CpuSnapshot:
    """Immutable snapshot of all CPU registers, flags, phase, and bus activity."""

    cycle: int
    phase: str
    pc: int
    ir: BinaryWord
    mar: int
    mdr: BinaryWord
    acc: BinaryWord
    flags: ALUFlags
    halted: bool
    decoded: Optional[DecodedInstruction]
    active_bus: str
    last_message: str
