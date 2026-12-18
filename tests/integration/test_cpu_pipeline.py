"""Integration test verifying NAND gates -> BinaryWord -> ALU16 -> Assembler -> VonNeumannCPU."""

from src.services.assembler import SAMPLE_PROGRAMS
from src.services.cpu import VonNeumannCPU


def test_full_assembly_to_gate_level_cpu_execution_pipeline():
    cpu = VonNeumannCPU()
    prog = cpu.assemble_and_load(SAMPLE_PROGRAMS["Sum 1..5 (Loop)"])
    assert "SUM" in prog.labels

    # Execute first instruction via step_instruction, then finish via run()
    first = cpu.step_instruction()
    assert first.cycle == 1
    assert first.acc.to_signed() == 5

    final = cpu.run(max_cycles=500)
    assert final.halted is True
    assert final.acc.to_signed() == 15
    assert cpu.read_memory(prog.labels["SUM"]).to_signed() == 15
    assert cpu.read_memory(prog.labels["N"]).to_signed() == 0
