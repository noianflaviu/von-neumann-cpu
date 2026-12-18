"""Unit tests for the 16-bit Von Neumann ISA encoder, decoder, and validators."""

import pytest

from src.maths_framework.binary_word import BinaryWord
from src.services.isa import (
    decode_instruction,
    encode_instruction,
    validate_address,
    validate_immediate,
    validate_shift,
)
from src.services.models import CpuValidationError


def test_encode_decode_all_instruction_forms():
    nop = encode_instruction("nop")
    assert nop.to_hex_str() == "0x0000"
    assert decode_instruction(nop).mnemonic == "NOP"

    lda = encode_instruction("LDA", 0x2A)
    assert lda.to_hex_str() == "0x102A"
    dec_lda = decode_instruction(lda)
    assert (dec_lda.mnemonic, dec_lda.operand) == ("LDA", 0x2A)

    ldi_pos = encode_instruction("LDI", 42)
    assert decode_instruction(ldi_pos).operand == 42
    ldi_neg = encode_instruction("LDI", -15)
    assert decode_instruction(ldi_neg).operand == -15

    shl = encode_instruction("SHL", 4)
    assert decode_instruction(shl).operand == 4
    hlt = encode_instruction("HLT")
    assert hlt.to_hex_str() == "0xF000"


def test_isa_validation_errors():
    for bad_addr in (True, -1, 256, "10"):
        with pytest.raises(CpuValidationError):
            validate_address(bad_addr)
    for bad_imm in (False, -2049, 2048, "5"):
        with pytest.raises(CpuValidationError):
            validate_immediate(bad_imm)
    for bad_sh in (True, -1, 17, "2"):
        with pytest.raises(CpuValidationError):
            validate_shift(bad_sh)

    with pytest.raises(CpuValidationError):
        encode_instruction(123)  # type: ignore[arg-type]
    with pytest.raises(CpuValidationError):
        encode_instruction("MUL", 2)
    with pytest.raises(CpuValidationError):
        encode_instruction("HLT", 1)
    with pytest.raises(CpuValidationError):
        decode_instruction("0x0000")  # type: ignore[arg-type]
