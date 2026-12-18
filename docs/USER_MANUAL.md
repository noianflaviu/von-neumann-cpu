# Von Neumann 16-bit CPU Simulator — Step-by-Step User Manual

## 1. Launching the Simulator & Choosing a Sample Program
Activate the virtual environment and run `python main.py` (or `python3 main.py`). The default program **Sum 1..5 (Loop)** is automatically assembled and loaded into unified RAM starting at `0x00`.

![Von Neumann Main View](screenshots/01_cpu_main_view.png)

## 2. Micro-Stepping the Fetch–Decode–Execute Cycle
1. Click **Step Phase** repeatedly to step through **FETCH** (`MEM[PC] -> MDR -> IR`), **DECODE** (`IR -> Control Unit`), and **EXECUTE** (`ALU16 / RAM / PC`).
2. Watch active hardware blocks and buses glow in the center diagram while `PC` (green) and `MAR` (yellow) move inside the **Unified RAM Inspector**.

![Fetch Decode Execute Micro-Step](screenshots/02_fetch_decode_step.png)

## 3. Running Programs to Completion & Inspecting Results
1. Click **Auto-Run** (adjustable with **Clock (ms)**) or **Run to HLT** to execute until `HLT`.
2. For **Sum 1..5 (Loop)**, execution halts cleanly with `ACC = 0x000F (dec 15)` and `SUM` updated in unified RAM. Click **Export** to save a full register and RAM report.

![Sum Program Halted Result](screenshots/03_sum_halted_result.png)

## 4. Exploring Bitwise Operations & Custom Assembly
1. Select **Bitwise & Shift Lab** (or write custom instructions using the **16-bit ISA Quick Reference**) and click **Assemble & Load**.
2. Observe the 16-bit binary readout bar for `ACC` and `IR` together with the `Z`, `N`, `C`, `V` status flag badges.

![Bitwise and Shift Lab](screenshots/04_bitwise_preset.png)

## 5. Crash-Proof Assembly & Runtime Validation
Entering invalid opcodes, undefined labels, or out-of-range operands (e.g., `BADOP 99`) triggers a clear **Assembly Error** dialog without crashing the application.

![Assembly Validation Error](screenshots/05_assembly_error.png)
