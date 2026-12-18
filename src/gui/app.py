"""Interactive desktop GUI for the 16-bit Von Neumann CPU Simulator."""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Optional

from src.gui.diagram_renderer import CpuDiagramRenderer
from src.services.assembler import SAMPLE_PROGRAMS
from src.services.cpu import VonNeumannCPU
from src.services.models import AssemblyError, CpuRuntimeError, CpuValidationError


class VonNeumannCpuApp:
    """Presentation layer (Tier 3) for assembling, micro-stepping, and inspecting the CPU."""

    BG_DARK = "#0f172a"
    BG_PANEL = "#1e293b"
    BG_CANVAS = "#020617"
    FG_TEXT = "#f8fafc"
    FG_MUTED = "#94a3b8"
    ACCENT = "#38bdf8"
    SUCCESS = "#4ade80"
    DANGER = "#f87171"

    def __init__(self, root: tk.Tk) -> None:
        """Initialize the CPU simulator window, service backend, and default program."""
        self._root = root
        self._root.title("Von Neumann 16-bit CPU Simulator (Fetch-Decode-Execute)")
        self._root.geometry("1300x820")
        self._root.minsize(1100, 680)
        self._root.configure(bg=self.BG_DARK)

        self._cpu = VonNeumannCPU()
        self._auto_running = False
        self._after_id: Optional[str] = None

        preset_names = list(SAMPLE_PROGRAMS.keys())
        self._preset_var = tk.StringVar(value=preset_names[0])
        self._speed_var = tk.IntVar(value=450)
        self._show_all_ram_var = tk.BooleanVar(value=False)

        self._acc_bin_var = tk.StringVar(value="")
        self._ir_bin_var = tk.StringVar(value="")
        self._status_var = tk.StringVar(value="Ready. Assemble a program or step through execution.")

        self._configure_styles()
        self._build_layout(preset_names)
        self._root.protocol("WM_DELETE_WINDOW", self._on_close)
        self._load_preset_into_editor(assemble=True)

    def _configure_styles(self) -> None:
        """Apply cohesive dark ttk styling using the cross-platform clam theme."""
        style = ttk.Style(self._root)
        style.theme_use("clam")
        style.configure("TFrame", background=self.BG_DARK)
        style.configure("Panel.TFrame", background=self.BG_PANEL)
        style.configure("TLabelframe", background=self.BG_PANEL, foreground=self.ACCENT, bordercolor="#334155")
        style.configure("TLabelframe.Label", background=self.BG_PANEL, foreground=self.ACCENT, font=("Helvetica", 10, "bold"))
        style.configure("TLabel", background=self.BG_PANEL, foreground=self.FG_TEXT)
        style.configure("TButton", background="#334155", foreground=self.FG_TEXT, padding=5, borderwidth=0)
        style.map("TButton", background=[("active", "#475569")])
        style.configure("Accent.TButton", background="#0284c7", foreground="#ffffff", padding=5, font=("Helvetica", 10, "bold"))
        style.map("Accent.TButton", background=[("active", "#0369a1")])
        style.configure("TCheckbutton", background=self.BG_PANEL, foreground=self.FG_TEXT)
        style.map("TCheckbutton", background=[("active", self.BG_PANEL)])
        style.configure(
            "Treeview",
            background=self.BG_CANVAS,
            foreground=self.FG_TEXT,
            fieldbackground=self.BG_CANVAS,
            rowheight=21,
            font=("Courier", 9),
        )
        style.configure("Treeview.Heading", background="#334155", foreground=self.ACCENT, font=("Helvetica", 9, "bold"))
        style.map("Treeview", background=[("selected", "#0284c7")])

    def _build_layout(self, preset_names: list) -> None:
        """Create the three-column layout: Assembly Editor | CPU Datapath | Unified RAM."""
        main = ttk.Frame(self._root)
        main.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # LEFT: Assembly Editor & Presets
        left = ttk.Frame(main, style="Panel.TFrame", width=345)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        left.pack_propagate(False)

        tk.Label(left, text="VON NEUMANN 16-BIT CPU", bg=self.BG_PANEL, fg=self.ACCENT, font=("Helvetica", 13, "bold")).pack(anchor="w", padx=12, pady=(10, 0))
        tk.Label(left, text="Gate-Level ALU16 & Two-Pass Assembler", bg=self.BG_PANEL, fg=self.FG_MUTED, font=("Helvetica", 9)).pack(anchor="w", padx=12, pady=(0, 6))

        preset_box = ttk.LabelFrame(left, text="Sample Programs")
        preset_box.pack(fill=tk.X, padx=10, pady=3)
        cb = ttk.Combobox(preset_box, textvariable=self._preset_var, values=preset_names, state="readonly")
        cb.pack(fill=tk.X, padx=8, pady=6)
        cb.bind("<<ComboboxSelected>>", lambda _e: self._load_preset_into_editor(assemble=True))

        editor_box = ttk.LabelFrame(left, text="Assembly Editor")
        editor_box.pack(fill=tk.BOTH, expand=True, padx=10, pady=3)
        self._editor = tk.Text(
            editor_box,
            bg=self.BG_CANVAS,
            fg=self.FG_TEXT,
            insertbackground=self.ACCENT,
            font=("Courier", 10),
            undo=True,
            highlightthickness=0,
            borderwidth=0,
            padx=8,
            pady=6,
        )
        self._editor.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        btn_row = ttk.Frame(left, style="Panel.TFrame")
        btn_row.pack(fill=tk.X, padx=10, pady=4)
        ttk.Button(btn_row, text="Assemble & Load", style="Accent.TButton", command=self._assemble_from_editor).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        ttk.Button(btn_row, text="Reset CPU", command=self._reset_cpu).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(btn_row, text="Export", command=self._export_report).pack(side=tk.LEFT)

        isa_box = ttk.LabelFrame(left, text="16-bit ISA Quick Reference")
        isa_box.pack(fill=tk.X, padx=10, pady=(3, 8))
        isa_text = (
            "Data : LDA addr | STA addr | LDI imm\n"
            "ALU  : ADD/SUB/AND/OR/XOR addr | NOT\n"
            "Shift: SHL n | SHR n  (n = 0..16)\n"
            "Flow : JMP/JZ/JN addr | NOP | HLT | DAT v"
        )
        tk.Label(isa_box, text=isa_text, bg=self.BG_PANEL, fg=self.FG_MUTED, justify=tk.LEFT, font=("Courier", 8)).pack(anchor="w", padx=8, pady=5)

        # CENTER: Execution Controls, Datapath Diagram, and Binary Readout
        center = ttk.Frame(main)
        center.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        ctrl_panel = ttk.Frame(center, style="Panel.TFrame")
        ctrl_panel.pack(fill=tk.X, pady=(0, 6))
        c_row = ttk.Frame(ctrl_panel, style="Panel.TFrame")
        c_row.pack(fill=tk.X, padx=10, pady=7)
        ttk.Button(c_row, text="Step Phase", style="Accent.TButton", command=self._step_phase).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(c_row, text="Step Instr", command=self._step_instruction).pack(side=tk.LEFT, padx=(0, 5))
        self._auto_btn = ttk.Button(c_row, text="Auto-Run", command=self._toggle_auto_run)
        self._auto_btn.pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(c_row, text="Run to HLT", command=self._run_to_halt).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Label(c_row, text="Clock (ms):").pack(side=tk.LEFT)
        ttk.Scale(c_row, from_=100, to=1200, variable=self._speed_var, length=100).pack(side=tk.LEFT, padx=5)

        self._diagram_canvas = tk.Canvas(center, bg=self.BG_CANVAS, highlightthickness=1, highlightbackground="#334155")
        self._diagram_canvas.pack(fill=tk.BOTH, expand=True, pady=(0, 6))
        self._diagram_canvas.bind("<Configure>", lambda _e: self._draw_diagram())

        readout = ttk.Frame(center, style="Panel.TFrame")
        readout.pack(fill=tk.X)
        tk.Label(readout, textvariable=self._acc_bin_var, bg=self.BG_PANEL, fg=self.SUCCESS, anchor="w", font=("Courier", 10, "bold")).pack(fill=tk.X, padx=12, pady=(6, 1))
        tk.Label(readout, textvariable=self._ir_bin_var, bg=self.BG_PANEL, fg=self.ACCENT, anchor="w", font=("Courier", 10)).pack(fill=tk.X, padx=12, pady=1)
        self._status_lbl = tk.Label(readout, textvariable=self._status_var, bg=self.BG_PANEL, fg=self.FG_TEXT, anchor="w", font=("Helvetica", 9))
        self._status_lbl.pack(fill=tk.X, padx=12, pady=(2, 7))

        # RIGHT: Unified RAM Inspector
        right = ttk.Frame(main, style="Panel.TFrame", width=350)
        right.pack(side=tk.LEFT, fill=tk.Y)
        right.pack_propagate(False)

        tk.Label(right, text="UNIFIED RAM INSPECTOR", bg=self.BG_PANEL, fg=self.ACCENT, font=("Helvetica", 11, "bold")).pack(anchor="w", padx=10, pady=(10, 0))
        tk.Label(right, text="Green = PC (Next Fetch)  |  Yellow = MAR", bg=self.BG_PANEL, fg=self.FG_MUTED, font=("Helvetica", 8)).pack(anchor="w", padx=10, pady=(0, 4))
        ttk.Checkbutton(right, text="Show all 256 RAM words", variable=self._show_all_ram_var, command=self._refresh_ram).pack(anchor="w", padx=10, pady=(0, 4))

        ram_frame = ttk.Frame(right, style="Panel.TFrame")
        ram_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))
        self._ram_tree = ttk.Treeview(ram_frame, columns=("addr", "hex", "dec", "src"), show="headings")
        for col, heading, width in (("addr", "Addr", 48), ("hex", "Hex", 60), ("dec", "Dec", 54), ("src", "Label / Source", 136)):
            self._ram_tree.heading(col, text=heading)
            self._ram_tree.column(col, width=width, anchor="w" if col == "src" else "center")
        self._ram_tree.tag_configure("pc", background="#14532d", foreground="#4ade80")
        self._ram_tree.tag_configure("mar", background="#422006", foreground="#facc15")
        self._ram_tree.tag_configure("active", foreground="#e2e8f0")
        self._ram_tree.tag_configure("empty", foreground="#475569")

        scroll = ttk.Scrollbar(ram_frame, orient=tk.VERTICAL, command=self._ram_tree.yview)
        self._ram_tree.configure(yscrollcommand=scroll.set)
        self._ram_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

    def _set_status(self, message: str, is_error: bool = False) -> None:
        """Update the status bar with normal or error highlighting."""
        self._status_var.set(message)
        self._status_lbl.configure(fg=self.DANGER if is_error else self.SUCCESS)

    def _stop_auto_run(self) -> None:
        """Stop automatic clock stepping and restore the Auto-Run button label."""
        self._auto_running = False
        if self._after_id is not None:
            self._root.after_cancel(self._after_id)
            self._after_id = None
        self._auto_btn.configure(text="Auto-Run")

    def _load_preset_into_editor(self, assemble: bool = True) -> None:
        """Populate the assembly editor with the chosen sample program."""
        self._stop_auto_run()
        name = self._preset_var.get()
        code = SAMPLE_PROGRAMS.get(name, "")
        self._editor.delete("1.0", tk.END)
        self._editor.insert("1.0", code)
        if assemble:
            self._assemble_from_editor()

    def _assemble_from_editor(self) -> None:
        """Compile the editor text via the two-pass Assembler and load it into RAM."""
        self._stop_auto_run()
        source = self._editor.get("1.0", tk.END)
        try:
            prog = self._cpu.assemble_and_load(source)
        except (AssemblyError, CpuValidationError) as exc:
            self._set_status(f"Assembly error: {exc}", is_error=True)
            messagebox.showerror("Assembly Error", str(exc))
            return
        self._set_status(f"Assembled {len(prog.words)} words into RAM. Ready at PC=0x00.")
        self._refresh_all()

    def _reset_cpu(self) -> None:
        """Reset registers to 0x00 without erasing the currently loaded RAM program."""
        self._stop_auto_run()
        self._cpu.reset(clear_memory=False)
        self._set_status("CPU registers reset to PC=0x00 (RAM preserved).")
        self._refresh_all()

    def _step_phase(self) -> None:
        """Execute a single Von Neumann micro-phase (FETCH, DECODE, or EXECUTE)."""
        self._stop_auto_run()
        try:
            snap = self._cpu.step_phase()
        except CpuRuntimeError as exc:
            self._set_status(str(exc), is_error=True)
            messagebox.showwarning("CPU Runtime Notice", str(exc))
            return
        self._set_status(snap.last_message)
        self._refresh_all()

    def _step_instruction(self) -> None:
        """Execute one complete Fetch-Decode-Execute instruction cycle."""
        self._stop_auto_run()
        try:
            snap = self._cpu.step_instruction()
        except CpuRuntimeError as exc:
            self._set_status(str(exc), is_error=True)
            messagebox.showwarning("CPU Runtime Notice", str(exc))
            return
        self._set_status(snap.last_message)
        self._refresh_all()

    def _run_to_halt(self) -> None:
        """Run continuously until HLT or infinite-loop safety cutoff (1000 cycles)."""
        self._stop_auto_run()
        try:
            snap = self._cpu.run(max_cycles=1000)
        except CpuRuntimeError as exc:
            self._set_status(str(exc), is_error=True)
            messagebox.showerror("CPU Runtime Error", str(exc))
            self._refresh_all()
            return
        self._set_status(f"Completed in {snap.cycle} cycles. Final ACC = {snap.acc.to_signed()} ({snap.acc.to_hex_str()}).")
        self._refresh_all()

    def _toggle_auto_run(self) -> None:
        """Start or pause timed micro-phase stepping."""
        if self._auto_running:
            self._stop_auto_run()
            self._set_status("Auto-run paused.")
            return
        if self._cpu.halted:
            self._set_status("CPU is halted. Click Reset CPU or Assemble & Load first.", is_error=True)
            messagebox.showwarning("CPU Halted", "CPU is halted. Click Reset CPU or Assemble & Load to run again.")
            return
        self._auto_running = True
        self._auto_btn.configure(text="Pause")
        self._auto_tick()

    def _auto_tick(self) -> None:
        """Execute one micro-phase per clock tick while Auto-Run is active."""
        if not self._auto_running:
            return
        if self._cpu.halted:
            self._stop_auto_run()
            return
        try:
            snap = self._cpu.step_phase()
        except CpuRuntimeError as exc:
            self._stop_auto_run()
            self._set_status(str(exc), is_error=True)
            return
        self._set_status(snap.last_message)
        self._refresh_all()
        if snap.halted:
            self._stop_auto_run()
        else:
            delay = max(100, int(self._speed_var.get()))
            self._after_id = self._root.after(delay, self._auto_tick)

    def _refresh_all(self) -> None:
        """Redraw the architecture diagram, binary readout bar, and RAM inspector."""
        snap = self._cpu.snapshot()
        self._acc_bin_var.set(
            f"ACC [16-bit]: {snap.acc.to_binary_str(grouped=True)}   ({snap.acc.to_hex_str()} | dec {snap.acc.to_signed()})"
        )
        self._ir_bin_var.set(
            f"IR  [16-bit]: {snap.ir.to_binary_str(grouped=True)}   ({snap.ir.to_hex_str()} | PC=0x{snap.pc:02X})"
        )
        self._draw_diagram()
        self._refresh_ram()

    def _draw_diagram(self) -> None:
        """Render the live Von Neumann CPU block diagram."""
        CpuDiagramRenderer.draw(self._diagram_canvas, self._cpu.snapshot())

    def _refresh_ram(self) -> None:
        """Populate the unified RAM table highlighting PC and MAR rows."""
        self._ram_tree.delete(*self._ram_tree.get_children())
        snap = self._cpu.snapshot()
        mem = self._cpu.memory
        src_map = self._cpu.source_map
        rev_labels = {addr: lbl for lbl, addr in self._cpu.labels.items()}
        show_all = self._show_all_ram_var.get()

        for addr, word in enumerate(mem):
            is_interesting = (addr < 64) or (not word.is_zero()) or (addr in (snap.pc, snap.mar)) or (addr in src_map)
            if not show_all and not is_interesting:
                continue
            lbl = f"{rev_labels[addr]}: " if addr in rev_labels else ""
            src = f"{lbl}{src_map.get(addr, '')}".strip()
            if addr == snap.pc:
                tag = "pc"
            elif addr == snap.mar:
                tag = "mar"
            elif not word.is_zero() or addr in src_map:
                tag = "active"
            else:
                tag = "empty"
            self._ram_tree.insert(
                "",
                tk.END,
                iid=str(addr),
                values=(f"0x{addr:02X}", word.to_hex_str(), str(word.to_signed()), src),
                tags=(tag,),
            )
        if self._ram_tree.exists(str(snap.pc)):
            self._ram_tree.see(str(snap.pc))

    def _export_report(self) -> None:
        """Save the formatted CPU state and active RAM report to a text file."""
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files", "*.txt")])
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(self._cpu.export_report())
            self._set_status(f"Exported CPU report to {path}")
        except OSError as exc:
            self._set_status(f"Export failed: {exc}", is_error=True)
            messagebox.showerror("Export Error", str(exc))

    def _on_close(self) -> None:
        """Cancel scheduled clock callbacks cleanly before closing."""
        self._stop_auto_run()
        self._root.destroy()


def launch_app() -> None:
    """Create the root Tkinter window and run the Von Neumann CPU Simulator."""
    root = tk.Tk()
    VonNeumannCpuApp(root)
    root.mainloop()


if __name__ == "__main__":
    launch_app()
