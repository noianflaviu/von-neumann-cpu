"""Unit tests for the two-pass Von Neumann Assembler."""

import pytest

from src.services.assembler import SAMPLE_PROGRAMS, Assembler
from src.services.models import AssemblyError


def test_assemble_valid_program_with_labels_comments_and_dat():
    src = """
    ; Test program with standalone label and hex/signed DAT
    START:
        LDI -5 # negative immediate
        ADD VAL
        STA 0x10
        HLT
    VAL: DAT 0x000A
    NEG: DAT -12
    POS: DAT 40000
    """
    prog = Assembler.assemble(src)
    assert len(prog.words) == 7
    assert prog.labels == {"START": 0, "VAL": 4, "NEG": 5, "POS": 6}
    assert prog.words[4].to_unsigned() == 10
    assert prog.words[5].to_signed() == -12
    assert prog.words[6].to_unsigned() == 40000
    assert 0 in prog.source_map

    for name, code in SAMPLE_PROGRAMS.items():
        assembled = Assembler.assemble(code)
        assert len(assembled.words) > 0, name


def test_assembler_error_handling():
    with pytest.raises(AssemblyError):
        Assembler.assemble(123)  # type: ignore[arg-type]
    with pytest.raises(AssemblyError):
        Assembler.assemble("   ; only comments\n# nothing")
    with pytest.raises(AssemblyError):
        Assembler.assemble("123BAD: HLT")
    with pytest.raises(AssemblyError):
        Assembler.assemble("LDA: HLT")
    with pytest.raises(AssemblyError):
        Assembler.assemble("DUP: NOP\nDUP: HLT")
    with pytest.raises(AssemblyError):
        Assembler.assemble("NOP\n" * 257)
    with pytest.raises(AssemblyError):
        Assembler.assemble("DAT 1 2")
    with pytest.raises(AssemblyError):
        Assembler.assemble("DAT 0xZZZZ")
    with pytest.raises(AssemblyError):
        Assembler.assemble("DAT 999999")
    with pytest.raises(AssemblyError):
        Assembler.assemble("HLT 1")
    with pytest.raises(AssemblyError):
        Assembler.assemble("LDA")
    with pytest.raises(AssemblyError):
        Assembler.assemble("LDA NOT_A_LABEL")
    with pytest.raises(AssemblyError):
        Assembler.assemble("LDA 0x1FF")
    with pytest.raises(AssemblyError):
        Assembler.assemble("FAKEOP 1")
