# Von Neumann 16-bit CPU Simulator (Fetch–Decode–Execute)

Interactive **16-bit Von Neumann CPU simulator** built from scratch in Python 3 using a **3-tier layered architecture**, spanning gate-level digital logic (`NAND`-derived adders and `ALU16`), a two-pass assembly compiler, unified 256-word RAM, and a live Fetch–Decode–Execute desktop visualizer.

## Key Features
- **Custom Digital Logic & Binary Framework (`src/maths_framework/`):** built from scratch with strict validation and **100% unit test coverage**:
  - Universal `NAND` gate deriving `NOT`, `AND`, `OR`, `XOR`, `Half Adder`, and `Full Adder`.
  - Immutable 16-bit `BinaryWord` (unsigned `0..65535`, two's complement signed `-32768..32767`, grouped binary, and uppercase hex).
  - Gate-level 16-bit `ALU16` (ripple-carry addition/subtraction, bitwise operations, logical shifts, and status flags `Z`, `N`, `C`, `V`).
- **ISA, Assembler & CPU Services (`src/services/`):** 16-instruction ISA (`NOP`, `LDA`, `STA`, `LDI`, `ADD`, `SUB`, `AND`, `OR`, `XOR`, `NOT`, `SHL`, `SHR`, `JMP`, `JZ`, `JN`, `HLT`), two-pass `Assembler` with labels/comments/`DAT` directives, micro-phase `VonNeumannCPU` (`FETCH -> DECODE -> EXECUTE`), infinite-loop protection, and text report export (**100% coverage**).
- **Interactive Desktop Visualizer (`src/gui/`):** assembly code editor with 4 sample programs, live CPU datapath canvas with glowing buses and status flags, 16-bit binary readout bar, and Unified RAM Inspector highlighting `PC` and `MAR`.

## Architecture (3-Tier Layered)
~~~text
src/
├── maths_framework/   # Tier 1: NAND Logic Gates, 16-bit BinaryWord, Gate-Level ALU16
├── services/          # Tier 2: 16-bit ISA, Two-Pass Assembler, VonNeumannCPU Engine
└── gui/               # Tier 3: Tkinter Assembly Editor, CpuDiagramRenderer, RAM Inspector
~~~

## Installation & Quick Start
1. Clone the repository:
~~~bash
git clone https://github.com/noianflaviu/von-neumann-cpu.git
cd von-neumann-cpu
~~~
2. Create a virtual environment and install dependencies (macOS / Linux):
~~~bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
~~~
   Or on Windows (PowerShell):
~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
~~~
3. Launch the simulator:
~~~bash
python main.py
~~~

## Tests & Coverage (100%)
~~~bash
pytest --cov=src/maths_framework --cov=src/services --cov-report=term-missing --cov-report=html:docs/coverage_report
~~~
- Summary table: [`docs/coverage_summary.txt`](docs/coverage_summary.txt)
- Full HTML coverage report: `docs/coverage_report/index.html`

## Documentation & User Manual
- Auto-generated API docs: `docs/api/index.html` (generated with `pdoc src -o docs/api`)
- Step-by-step User Manual: [`docs/USER_MANUAL.md`](docs/USER_MANUAL.md)
