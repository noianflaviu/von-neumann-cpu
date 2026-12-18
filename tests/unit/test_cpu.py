"""Unit tests covering every opcode, micro-phase, and error path of VonNeumannCPU."""

import pytest

from src.maths_framework.binary_word import BinaryWord
from src.services.assembler import SAMPLE_PROGRAMS
from src.services.cpu import VonNeumannCPU
from src.services.models import CpuRuntimeError, CpuValidationError


def test_micro_phase_stepping_and_all_opcodes():
    cpu = VonNeumannCPU()
    src = """
        NOP
        LDI 6
        ADD A
        SUB B
        AND MASK
        OR FLAG
        XOR FLAG
        NOT
        SHL 1
        SHR 1
        STA OUT
        LDA ZERO_VAL
        JZ SKIP_NEG
        NOP
    SKIP_NEG:
        LDA NEG_VAL
        JN END_PROG
        NOP
    END_PROG:
        LDA OUT
        HLT
    A:        DAT 4
    B:        DAT 2
    MASK:     DAT 0x00FF
    FLAG:     DAT 0x0001
    ZERO_VAL: DAT 0
    NEG_VAL:  DAT -3
    OUT:      DAT 0
    """
    cpu.assemble_and_load(src)
    assert cpu.phase == "FETCH"
    assert cpu.halted is False
    assert len(cpu.memory) == 256
    assert "END_PROG" in cpu.labels
    assert 0 in cpu.source_map

    # Step first instruction (NOP) by micro-phases
    s1 = cpu.step_phase()
    assert s1.phase == "DECODE"
    s2 = cpu.step_phase()
    assert s2.phase == "EXECUTE"
    assert s2.decoded is not None and s2.decoded.mnemonic == "NOP"
    s3 = cpu.step_phase()
    assert s3.phase == "FETCH"
    assert cpu.cycle_count == 1
    assert len(cpu.history) == 3

    # Finish rest of program to HLT
    final = cpu.run(max_cycles=100)
    assert final.halted is True
    assert cpu.read_memory(cpu.labels["OUT"]) == final.acc
    # Calling run() while already halted returns current snapshot safely
    assert cpu.run().halted is True

    report = cpu.export_report()
    assert "Von Neumann 16-bit CPU State Report" in report
    assert "OUT:" in report


def test_branch_not_taken_memory_ops_and_error_handling():
    cpu = VonNeumannCPU()
    # Exercises JZ not-taken (Z=0) and JN not-taken (N=0) plus JMP
    cpu.assemble_and_load("LDI 5\nJZ TARGET\nJN TARGET\nJMP TARGET\nNOP\nTARGET: HLT\n")
    snap = cpu.run()
    assert snap.acc.to_signed() == 5
    assert snap.halted is True

    # Halted step errors
    with pytest.raises(CpuRuntimeError):
        cpu.step_phase()
    with pytest.raises(CpuRuntimeError):
        cpu.step_instruction()

    # Infinite loop protection
    cpu.assemble_and_load("LOOP: JMP LOOP\n")
    with pytest.raises(CpuRuntimeError):
        cpu.run(max_cycles=10)

    # Validation errors on reset, memory, load_program, and run
    with pytest.raises(CpuValidationError):
        cpu.reset(clear_memory="yes")  # type: ignore[arg-type]
    cpu.write_memory(10, BinaryWord.from_unsigned(42))
    assert cpu.read_memory(10).to_unsigned() == 42
    with pytest.raises(CpuValidationError):
        cpu.write_memory(10, 42)  # type: ignore[arg-type]
    with pytest.raises(CpuValidationError):
        cpu.load_program([])
    with pytest.raises(CpuValidationError):
        cpu.load_program([BinaryWord.from_unsigned(0)] * 257)
    with pytest.raises(CpuValidationError):
        cpu.load_program(["0x0000"])  # type: ignore[list-item]
    with pytest.raises(CpuValidationError):
        cpu.run(max_cycles=0)
    with pytest.raises(CpuValidationError):
        cpu.run(max_cycles=True)


def test_all_sample_programs_produce_exact_results():
    cpu = VonNeumannCPU()
    cpu.assemble_and_load(SAMPLE_PROGRAMS["Sum 1..5 (Loop)"])
    assert cpu.run().acc.to_signed() == 15

    cpu.assemble_and_load(SAMPLE_PROGRAMS["Multiply 6 x 4"])
    assert cpu.run().acc.to_signed() == 24

    cpu.assemble_and_load(SAMPLE_PROGRAMS["Max of Two Numbers"])
    assert cpu.run().acc.to_signed() == 27

    cpu.assemble_and_load(SAMPLE_PROGRAMS["Bitwise & Shift Lab"])
    final = cpu.run()
    assert cpu.read_memory(cpu.labels["OUT"]).to_signed() == 8
    assert final.acc.to_signed() == -9
