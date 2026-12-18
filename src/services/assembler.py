"""Two-pass Von Neumann assembly compiler with labels, comments, and DAT directives."""

from typing import Dict, List, Tuple

from src.maths_framework.binary_word import BinaryWord
from src.maths_framework.exceptions import InvalidWordError
from src.services.isa import encode_instruction
from src.services.models import (
    MEMORY_SIZE,
    MNEMONIC_TO_OPCODE,
    NO_OPERAND_OPCODES,
    AssembledProgram,
    AssemblyError,
    CpuValidationError,
)

SAMPLE_PROGRAMS: Dict[str, str] = {
    "Sum 1..5 (Loop)": (
        "; Compute 1 + 2 + 3 + 4 + 5 = 15\n"
        "LOOP:  LDA N\n"
        "       JZ DONE\n"
        "       LDA SUM\n"
        "       ADD N\n"
        "       STA SUM\n"
        "       LDA N\n"
        "       SUB ONE\n"
        "       STA N\n"
        "       JMP LOOP\n"
        "DONE:  LDA SUM\n"
        "       HLT\n"
        "N:     DAT 5\n"
        "ONE:   DAT 1\n"
        "SUM:   DAT 0\n"
    ),
    "Multiply 6 x 4": (
        "; Compute 6 * 4 = 24 via repeated addition\n"
        "LOOP:  LDA COUNT\n"
        "       JZ DONE\n"
        "       LDA RES\n"
        "       ADD A\n"
        "       STA RES\n"
        "       LDA COUNT\n"
        "       SUB ONE\n"
        "       STA COUNT\n"
        "       JMP LOOP\n"
        "DONE:  LDA RES\n"
        "       HLT\n"
        "A:     DAT 6\n"
        "COUNT: DAT 4\n"
        "ONE:   DAT 1\n"
        "RES:   DAT 0\n"
    ),
    "Max of Two Numbers": (
        "; Compute max(A, B) using signed subtraction and JN\n"
        "       LDA A\n"
        "       SUB B\n"
        "       JN B_BIG\n"
        "       LDA A\n"
        "       JMP STORE\n"
        "B_BIG: LDA B\n"
        "STORE: STA MAX\n"
        "       HLT\n"
        "A:     DAT 14\n"
        "B:     DAT 27\n"
        "MAX:   DAT 0\n"
    ),
    "Bitwise & Shift Lab": (
        "; Demonstrate LDI, SHL, OR, XOR, SHR, STA, and NOT\n"
        "       LDI 5\n"
        "       SHL 2\n"
        "       OR MASK\n"
        "       XOR MASK\n"
        "       SHR 1\n"
        "       STA OUT\n"
        "       NOT\n"
        "       HLT\n"
        "MASK:  DAT 0x000F\n"
        "OUT:   DAT 0\n"
    ),
}


class Assembler:
    """Compiles human-readable assembly source into 16-bit Von Neumann machine words."""

    @staticmethod
    def _is_valid_label(name: str) -> bool:
        """Return True if name is a valid assembly label identifier."""
        return (
            bool(name)
            and (name[0].isalpha() or name[0] == "_")
            and all(ch.isalnum() or ch == "_" for ch in name)
        )

    @staticmethod
    def _parse_int_literal(token: str, line_no: int) -> int:
        """Parse a decimal or 0x-prefixed hexadecimal integer literal."""
        try:
            if token.lower().startswith("0x"):
                return int(token, 16)
            return int(token, 10)
        except ValueError as exc:
            raise AssemblyError(f"Line {line_no}: Invalid numeric operand '{token}'.") from exc

    @classmethod
    def _parse_data_word(cls, token: str, line_no: int) -> BinaryWord:
        """Convert a DAT operand token into a validated 16-bit BinaryWord."""
        try:
            if token.lower().startswith("0x"):
                return BinaryWord.from_hex_str(token)
            val = cls._parse_int_literal(token, line_no)
            return BinaryWord.from_signed(val) if val < 0 else BinaryWord.from_unsigned(val)
        except InvalidWordError as exc:
            raise AssemblyError(f"Line {line_no}: Invalid DAT value '{token}': {exc}") from exc

    @classmethod
    def assemble(cls, source: str) -> AssembledProgram:
        """Compile assembly source code in two passes (labels first, then encoding)."""
        if not isinstance(source, str):
            raise AssemblyError("Assembly source must be a string.")

        labels: Dict[str, int] = {}
        source_map: Dict[int, str] = {}
        parsed_lines: List[Tuple[int, int, str]] = []
        addr = 0

        # Pass 1: strip comments, record labels, assign RAM addresses
        for line_no, raw_line in enumerate(source.splitlines(), start=1):
            clean = raw_line.split(";", 1)[0].split("#", 1)[0].strip()
            if not clean:
                continue

            if ":" in clean:
                raw_label, remainder = clean.split(":", 1)
                lbl = raw_label.strip().upper()
                if not cls._is_valid_label(lbl) or lbl in MNEMONIC_TO_OPCODE or lbl == "DAT":
                    raise AssemblyError(f"Line {line_no}: Invalid or reserved label '{raw_label.strip()}'.")
                if lbl in labels:
                    raise AssemblyError(f"Line {line_no}: Duplicate label '{lbl}'.")
                labels[lbl] = addr
                clean = remainder.strip()
                if not clean:
                    continue

            if addr >= MEMORY_SIZE:
                raise AssemblyError(f"Line {line_no}: Program exceeds {MEMORY_SIZE}-word RAM limit.")
            parsed_lines.append((line_no, addr, clean))
            source_map[addr] = clean
            addr += 1

        if not parsed_lines:
            raise AssemblyError("Assembly source contains no instructions or data.")

        # Pass 2: encode every instruction or DAT word
        words: List[BinaryWord] = []
        for line_no, _addr, text in parsed_lines:
            parts = text.split()
            op = parts[0].upper()

            if op == "DAT":
                if len(parts) != 2:
                    raise AssemblyError(f"Line {line_no}: DAT requires exactly 1 value.")
                words.append(cls._parse_data_word(parts[1], line_no))
            elif op in NO_OPERAND_OPCODES:
                if len(parts) != 1:
                    raise AssemblyError(f"Line {line_no}: '{op}' takes no operands.")
                words.append(encode_instruction(op))
            elif op in MNEMONIC_TO_OPCODE:
                if len(parts) != 2:
                    raise AssemblyError(f"Line {line_no}: '{op}' requires exactly 1 operand.")
                arg = parts[1]
                arg_upper = arg.upper()
                operand = labels[arg_upper] if arg_upper in labels else cls._parse_int_literal(arg, line_no)
                try:
                    words.append(encode_instruction(op, operand))
                except CpuValidationError as exc:
                    raise AssemblyError(f"Line {line_no}: {exc}") from exc
            else:
                raise AssemblyError(f"Line {line_no}: Unknown instruction '{parts[0]}'.")

        return AssembledProgram(words=tuple(words), source_map=source_map, labels=labels)
