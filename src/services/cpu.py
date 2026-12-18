"""16-bit Von Neumann CPU simulator with Fetch-Decode-Execute micro-stepping."""

from typing import Dict, List, Optional, Sequence

from src.maths_framework.alu import ALU16, ALUFlags
from src.maths_framework.binary_word import BinaryWord
from src.services.assembler import Assembler
from src.services.isa import decode_instruction, validate_address, validate_shift
from src.services.models import (
    MEMORY_SIZE,
    AssembledProgram,
    CpuRuntimeError,
    CpuSnapshot,
    CpuValidationError,
    DecodedInstruction,
)


class VonNeumannCPU:
    """Simulates a 16-bit unified-memory Von Neumann processor built on ALU16."""

    def __init__(self) -> None:
        """Initialize a clean 256-word RAM and zeroed processor registers."""
        self._memory: List[BinaryWord] = []
        self._pc: int = 0
        self._ir: BinaryWord = BinaryWord.from_unsigned(0)
        self._mar: int = 0
        self._mdr: BinaryWord = BinaryWord.from_unsigned(0)
        self._acc: BinaryWord = BinaryWord.from_unsigned(0)
        self._flags: ALUFlags = ALUFlags(zero=True, negative=False, carry=False, overflow=False)
        self._phase: str = "FETCH"
        self._decoded: Optional[DecodedInstruction] = None
        self._halted: bool = False
        self._cycle_count: int = 0
        self._active_bus: str = "IDLE"
        self._last_message: str = "CPU initialized."
        self._source_map: Dict[int, str] = {}
        self._labels: Dict[str, int] = {}
        self._history: List[CpuSnapshot] = []
        self.reset(clear_memory=True)

    @property
    def memory(self) -> List[BinaryWord]:
        """Return a shallow copy of the 256-word unified RAM."""
        return list(self._memory)

    @property
    def source_map(self) -> Dict[int, str]:
        """Return address-to-assembly source mapping for the loaded program."""
        return dict(self._source_map)

    @property
    def labels(self) -> Dict[str, int]:
        """Return label-to-address symbol table for the loaded program."""
        return dict(self._labels)

    @property
    def halted(self) -> bool:
        """Return True if the CPU has executed HLT."""
        return self._halted

    @property
    def phase(self) -> str:
        """Return the next micro-phase to execute (FETCH, DECODE, or EXECUTE)."""
        return self._phase

    @property
    def cycle_count(self) -> int:
        """Return the number of completed instructions."""
        return self._cycle_count

    @property
    def history(self) -> List[CpuSnapshot]:
        """Return the chronological trace of executed micro-phase snapshots."""
        return list(self._history)

    def reset(self, clear_memory: bool = False) -> None:
        """Reset all CPU registers and flags, optionally wiping unified RAM."""
        if not isinstance(clear_memory, bool):
            raise CpuValidationError("clear_memory must be a boolean.")
        if clear_memory or not self._memory:
            self._memory = [BinaryWord.from_unsigned(0) for _ in range(MEMORY_SIZE)]
            self._source_map = {}
            self._labels = {}
        self._pc = 0
        self._ir = BinaryWord.from_unsigned(0)
        self._mar = 0
        self._mdr = BinaryWord.from_unsigned(0)
        self._acc = BinaryWord.from_unsigned(0)
        self._flags = ALUFlags(zero=True, negative=False, carry=False, overflow=False)
        self._phase = "FETCH"
        self._decoded = None
        self._halted = False
        self._cycle_count = 0
        self._active_bus = "IDLE"
        self._last_message = "CPU reset. Ready to FETCH at 0x00."
        self._history = []

    def read_memory(self, address: int) -> BinaryWord:
        """Read a 16-bit word from a validated RAM address."""
        return self._memory[validate_address(address)]

    def write_memory(self, address: int, word: BinaryWord) -> None:
        """Write a validated 16-bit BinaryWord to RAM."""
        idx = validate_address(address)
        if not isinstance(word, BinaryWord):
            raise CpuValidationError("Memory value must be a BinaryWord instance.")
        self._memory[idx] = word

    def load_program(self, words: Sequence[BinaryWord]) -> None:
        """Reset RAM and load a sequence of 16-bit machine words starting at address 0x00."""
        if not isinstance(words, (list, tuple)) or len(words) == 0:
            raise CpuValidationError("Program words must be a non-empty list or tuple.")
        if len(words) > MEMORY_SIZE:
            raise CpuValidationError(f"Program length exceeds {MEMORY_SIZE} words.")
        for w in words:
            if not isinstance(w, BinaryWord):
                raise CpuValidationError("All program entries must be BinaryWord instances.")
        self.reset(clear_memory=True)
        for idx, word in enumerate(words):
            self._memory[idx] = word
        self._last_message = f"Loaded {len(words)} words into RAM (0x00..0x{len(words) - 1:02X})."

    def assemble_and_load(self, source: str) -> AssembledProgram:
        """Assemble source code and load the resulting machine code into RAM."""
        program = Assembler.assemble(source)
        self.load_program(program.words)
        self._source_map = dict(program.source_map)
        self._labels = dict(program.labels)
        return program

    def snapshot(self) -> CpuSnapshot:
        """Return an immutable snapshot of the current CPU state."""
        return CpuSnapshot(
            cycle=self._cycle_count,
            phase=self._phase,
            pc=self._pc,
            ir=self._ir,
            mar=self._mar,
            mdr=self._mdr,
            acc=self._acc,
            flags=self._flags,
            halted=self._halted,
            decoded=self._decoded,
            active_bus=self._active_bus,
            last_message=self._last_message,
        )

    def _update_zn_flags(self, word: BinaryWord) -> None:
        """Update Zero and Negative status flags after a data load."""
        self._flags = ALUFlags(
            zero=word.is_zero(),
            negative=word.is_negative(),
            carry=False,
            overflow=False,
        )

    def _execute_decoded(self, dec: DecodedInstruction) -> None:
        """Execute a decoded instruction across ALU, memory, and control unit."""
        m, op = dec.mnemonic, dec.operand

        if m == "NOP":
            self._active_bus = "CU (NOP)"
            self._last_message = "EXECUTE NOP: No operation."
        elif m == "LDA":
            self._mar = validate_address(op)
            self._mdr = self._memory[self._mar]
            self._acc = self._mdr
            self._update_zn_flags(self._acc)
            self._active_bus = f"MEM[0x{self._mar:02X}] -> MDR -> ACC"
            self._last_message = f"EXECUTE LDA 0x{self._mar:02X}: ACC = {self._acc.to_signed()} ({self._acc.to_hex_str()})."
        elif m == "STA":
            self._mar = validate_address(op)
            self._mdr = self._acc
            self._memory[self._mar] = self._mdr
            self._active_bus = f"ACC -> MDR -> MEM[0x{self._mar:02X}]"
            self._last_message = f"EXECUTE STA 0x{self._mar:02X}: Stored {self._acc.to_signed()} ({self._acc.to_hex_str()})."
        elif m == "LDI":
            self._acc = BinaryWord.from_signed(op)
            self._update_zn_flags(self._acc)
            self._active_bus = "IR(IMM) -> ACC"
            self._last_message = f"EXECUTE LDI {op}: ACC = {self._acc.to_signed()} ({self._acc.to_hex_str()})."
        elif m in ("ADD", "SUB", "AND", "OR", "XOR"):
            self._mar = validate_address(op)
            self._mdr = self._memory[self._mar]
            self._acc, self._flags = ALU16.execute(m, self._acc, self._mdr)
            self._active_bus = f"ACC {m} MEM[0x{self._mar:02X}] -> ALU -> ACC"
            self._last_message = f"EXECUTE {m} 0x{self._mar:02X}: ACC = {self._acc.to_signed()} ({self._acc.to_hex_str()})."
        elif m == "NOT":
            self._acc, self._flags = ALU16.execute("NOT", self._acc)
            self._active_bus = "ACC -> ALU(NOT) -> ACC"
            self._last_message = f"EXECUTE NOT: ACC = {self._acc.to_signed()} ({self._acc.to_hex_str()})."
        elif m in ("SHL", "SHR"):
            count = validate_shift(op)
            self._acc, self._flags = ALU16.execute(m, self._acc, BinaryWord.from_unsigned(count))
            self._active_bus = f"ACC -> ALU({m} {count}) -> ACC"
            self._last_message = f"EXECUTE {m} {count}: ACC = {self._acc.to_signed()} ({self._acc.to_hex_str()})."
        elif m == "JMP":
            target = validate_address(op)
            self._pc = target
            self._active_bus = f"CU -> PC (0x{target:02X})"
            self._last_message = f"EXECUTE JMP 0x{target:02X}: PC set to 0x{target:02X}."
        elif m == "JZ":
            target = validate_address(op)
            if self._flags.zero:
                self._pc = target
                self._active_bus = f"CU(Z=1) -> PC (0x{target:02X})"
                self._last_message = f"EXECUTE JZ 0x{target:02X}: Taken (Z=1)."
            else:
                self._active_bus = "CU(Z=0) -> NEXT"
                self._last_message = f"EXECUTE JZ 0x{target:02X}: Not taken (Z=0)."
        elif m == "JN":
            target = validate_address(op)
            if self._flags.negative:
                self._pc = target
                self._active_bus = f"CU(N=1) -> PC (0x{target:02X})"
                self._last_message = f"EXECUTE JN 0x{target:02X}: Taken (N=1)."
            else:
                self._active_bus = "CU(N=0) -> NEXT"
                self._last_message = f"EXECUTE JN 0x{target:02X}: Not taken (N=0)."
        else:
            self._halted = True
            self._active_bus = "HALTED"
            self._last_message = "EXECUTE HLT: Processor halted cleanly."

    def step_phase(self) -> CpuSnapshot:
        """Advance the Von Neumann CPU by exactly one micro-phase (FETCH, DECODE, or EXECUTE)."""
        if self._halted:
            raise CpuRuntimeError("CPU is halted. Reset or load a program to run again.")

        if self._phase == "FETCH":
            self._mar = self._pc
            self._mdr = self._memory[self._mar]
            self._ir = self._mdr
            next_pc, _ = ALU16.add(BinaryWord.from_unsigned(self._pc), BinaryWord.from_unsigned(1))
            self._pc = next_pc.to_unsigned() % MEMORY_SIZE
            self._decoded = None
            self._phase = "DECODE"
            self._active_bus = f"MEM[0x{self._mar:02X}] -> MDR -> IR"
            self._last_message = f"FETCH: Loaded {self._ir.to_hex_str()} from 0x{self._mar:02X}; PC -> 0x{self._pc:02X}."
        elif self._phase == "DECODE":
            self._decoded = decode_instruction(self._ir)
            self._phase = "EXECUTE"
            self._active_bus = "IR -> Control Unit (DECODE)"
            self._last_message = f"DECODE: {self._decoded.mnemonic} (operand={self._decoded.operand})."
        else:
            assert self._decoded is not None
            self._execute_decoded(self._decoded)
            self._cycle_count += 1
            self._phase = "FETCH"

        snap = self.snapshot()
        self._history.append(snap)
        return snap

    def step_instruction(self) -> CpuSnapshot:
        """Complete one full Fetch-Decode-Execute instruction cycle."""
        if self._halted:
            raise CpuRuntimeError("CPU is halted. Reset or load a program to run again.")
        snap = self.step_phase()
        while self._phase != "FETCH":
            snap = self.step_phase()
        return snap

    def run(self, max_cycles: int = 1000) -> CpuSnapshot:
        """Execute instructions until HLT or raise CpuRuntimeError if max_cycles is exceeded."""
        if isinstance(max_cycles, bool) or not isinstance(max_cycles, int) or not (1 <= max_cycles <= 100000):
            raise CpuValidationError("max_cycles must be an integer between 1 and 100000.")
        if self._halted:
            return self.snapshot()
        executed = 0
        while not self._halted and executed < max_cycles:
            self.step_instruction()
            executed += 1
        if not self._halted:
            raise CpuRuntimeError(f"Execution exceeded max_cycles limit ({max_cycles}).")
        return self.snapshot()

    def export_report(self) -> str:
        """Serialize current CPU registers, flags, and non-zero RAM cells as a text report."""
        f = self._flags
        lines = [
            "Von Neumann 16-bit CPU State Report",
            f"Status: {'HALTED' if self._halted else self._phase}  |  Cycles: {self._cycle_count}",
            f"PC:  0x{self._pc:02X} ({self._pc})",
            f"IR:  {self._ir.to_hex_str()} ({self._ir.to_binary_str(grouped=True)})",
            f"MAR: 0x{self._mar:02X}  |  MDR: {self._mdr.to_hex_str()}",
            f"ACC: {self._acc.to_hex_str()} (signed={self._acc.to_signed()}, unsigned={self._acc.to_unsigned()})",
            f"Flags: Z={int(f.zero)} N={int(f.negative)} C={int(f.carry)} V={int(f.overflow)}",
            "",
            "Active RAM Cells:",
        ]
        rev_labels = {addr: lbl for lbl, addr in self._labels.items()}
        for addr, word in enumerate(self._memory):
            if not word.is_zero() or addr in self._source_map:
                lbl = f"{rev_labels[addr]}: " if addr in rev_labels else ""
                src = self._source_map.get(addr, "")
                lines.append(f"  0x{addr:02X}: {word.to_hex_str()} ({word.to_signed():6d})  {lbl}{src}")
        return "\n".join(lines)
