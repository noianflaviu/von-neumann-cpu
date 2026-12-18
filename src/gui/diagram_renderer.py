"""Interactive canvas renderer for the 16-bit Von Neumann CPU datapath diagram."""

import tkinter as tk
from typing import Tuple

from src.services.models import CpuSnapshot


class CpuDiagramRenderer:
    """Draws Control Unit, ALU16, Memory Interface, and active buses for a CpuSnapshot."""

    PHASE_COLORS = {
        "FETCH": "#38bdf8",
        "DECODE": "#facc15",
        "EXECUTE": "#4ade80",
    }

    @staticmethod
    def _draw_box(
        canvas: tk.Canvas,
        rect: Tuple[float, float, float, float],
        title: str,
        outline: str,
        fill: str = "#0f172a",
        width: int = 2,
    ) -> None:
        """Render a labeled hardware unit rectangle on the canvas."""
        x0, y0, x1, y1 = rect
        canvas.create_rectangle(x0, y0, x1, y1, fill=fill, outline=outline, width=width)
        canvas.create_rectangle(x0, y0, x1, y0 + 24, fill="#1e293b", outline=outline, width=1)
        canvas.create_text(
            (x0 + x1) / 2,
            y0 + 12,
            text=title,
            fill=outline,
            font=("Helvetica", 9, "bold"),
        )

    @classmethod
    def draw(cls, canvas: tk.Canvas, snap: CpuSnapshot) -> None:
        """Render all hardware blocks, register values, flags, and active bus arrows."""
        canvas.delete("all")
        w = max(460, canvas.winfo_width())
        h = max(340, canvas.winfo_height())

        pad = 16
        mid_x = w * 0.54
        cu_rect = (pad, 44, mid_x - 32, h * 0.50)
        alu_rect = (pad, h * 0.56, mid_x - 32, h - 18)
        mem_rect = (mid_x + 32, 44, w - pad, h - 18)

        # Top Phase Banner
        phase_txt = "HALTED" if snap.halted else f"NEXT PHASE: {snap.phase}"
        phase_col = "#f87171" if snap.halted else cls.PHASE_COLORS.get(snap.phase, "#38bdf8")
        canvas.create_text(
            pad,
            14,
            anchor="nw",
            text=f"CYCLE: {snap.cycle}   |   {phase_txt}   |   BUS: {snap.active_bus}",
            fill=phase_col,
            font=("Courier", 10, "bold"),
        )

        bus_upper = snap.active_bus.upper()
        cu_active = any(k in bus_upper for k in ("CU", "IR", "PC", "DECODE"))
        alu_active = "ALU" in bus_upper or "ACC" in bus_upper
        mem_active = "MEM" in bus_upper or "MDR" in bus_upper

        # Draw hardware unit boxes
        cls._draw_box(
            canvas,
            cu_rect,
            "CONTROL UNIT (CU)",
            "#38bdf8" if cu_active else "#475569",
            width=3 if cu_active else 2,
        )
        cls._draw_box(
            canvas,
            alu_rect,
            "ALU16 & ACCUMULATOR",
            "#4ade80" if alu_active else "#475569",
            width=3 if alu_active else 2,
        )
        cls._draw_box(
            canvas,
            mem_rect,
            "MEMORY INTERFACE & UNIFIED RAM",
            "#facc15" if mem_active else "#475569",
            width=3 if mem_active else 2,
        )

        # Populate Control Unit registers
        cx0, cy0, cx1, cy1 = cu_rect
        dec_txt = (
            f"{snap.decoded.mnemonic} ({snap.decoded.operand})"
            if snap.decoded is not None
            else "---"
        )
        cu_lines = [
            f"PC  : 0x{snap.pc:02X}  ({snap.pc})",
            f"IR  : {snap.ir.to_hex_str()}",
            f"DEC : {dec_txt}",
            f"STAT: {'HALTED' if snap.halted else 'RUNNING'}",
        ]
        for idx, line in enumerate(cu_lines):
            canvas.create_text(
                cx0 + 14,
                cy0 + 40 + idx * 24,
                anchor="w",
                text=line,
                fill="#f8fafc",
                font=("Courier", 10, "bold" if idx < 2 else "normal"),
            )

        # Populate ALU & Flags
        ax0, ay0, ax1, ay1 = alu_rect
        canvas.create_text(
            ax0 + 14,
            ay0 + 42,
            anchor="w",
            text=f"ACC : {snap.acc.to_hex_str()}  (dec {snap.acc.to_signed()})",
            fill="#4ade80",
            font=("Courier", 11, "bold"),
        )
        canvas.create_text(
            ax0 + 14,
            ay0 + 68,
            anchor="w",
            text="Gate-Level 16-bit Ripple Adder + NAND Logic",
            fill="#94a3b8",
            font=("Helvetica", 8),
        )

        # Status Flag badges (Z, N, C, V)
        flag_items = [
            ("Z", snap.flags.zero),
            ("N", snap.flags.negative),
            ("C", snap.flags.carry),
            ("V", snap.flags.overflow),
        ]
        badge_y = ay0 + 96
        for idx, (label, is_on) in enumerate(flag_items):
            bx0 = ax0 + 14 + idx * 54
            bx1 = bx0 + 44
            bg = "#14532d" if is_on else "#1e293b"
            fg = "#4ade80" if is_on else "#64748b"
            canvas.create_rectangle(bx0, badge_y, bx1, badge_y + 26, fill=bg, outline=fg, width=1.5)
            canvas.create_text(
                (bx0 + bx1) / 2,
                badge_y + 13,
                text=f"{label}={int(is_on)}",
                fill=fg,
                font=("Courier", 9, "bold"),
            )

        # Populate Memory Interface & Unified RAM visual block
        mx0, my0, mx1, my1 = mem_rect
        canvas.create_text(
            mx0 + 14,
            my0 + 44,
            anchor="w",
            text=f"MAR : 0x{snap.mar:02X} ({snap.mar})",
            fill="#facc15",
            font=("Courier", 10, "bold"),
        )
        canvas.create_text(
            mx0 + 14,
            my0 + 70,
            anchor="w",
            text=f"MDR : {snap.mdr.to_hex_str()}",
            fill="#f8fafc",
            font=("Courier", 10, "bold"),
        )
        canvas.create_text(
            mx0 + 14,
            my0 + 96,
            anchor="w",
            text=f"VAL : {snap.mdr.to_signed()} (signed)",
            fill="#94a3b8",
            font=("Courier", 9),
        )

        # Inner Unified Memory architecture card
        ram_box = (mx0 + 14, my0 + 126, mx1 - 14, my1 - 16)
        canvas.create_rectangle(*ram_box, fill="#020617", outline="#334155", width=1.5)
        rcx = (ram_box[0] + ram_box[2]) / 2
        rcy = (ram_box[1] + ram_box[3]) / 2
        canvas.create_text(
            rcx,
            rcy - 26,
            text="UNIFIED RAM",
            fill="#38bdf8",
            font=("Helvetica", 10, "bold"),
        )
        canvas.create_text(
            rcx,
            rcy - 4,
            text="256 x 16-bit Words",
            fill="#e2e8f0",
            font=("Courier", 9),
        )
        canvas.create_text(
            rcx,
            rcy + 18,
            text="Instructions + Data",
            fill="#94a3b8",
            font=("Helvetica", 8),
        )
        canvas.create_text(
            rcx,
            rcy + 36,
            text="(Von Neumann Bottleneck)",
            fill="#64748b",
            font=("Helvetica", 8, "italic"),
        )

        # Connecting Buses (Arrows)
        bus_y1 = (cy0 + cy1) / 2
        bus_y2 = (ay0 + ay1) / 2
        # CU <-> Memory Bus
        col_cm = "#38bdf8" if (cu_active and mem_active) else "#334155"
        canvas.create_line(
            cx1, bus_y1, mx0, bus_y1, fill=col_cm, width=3 if col_cm != "#334155" else 2, arrow=tk.BOTH
        )
        canvas.create_text((cx1 + mx0) / 2, bus_y1 - 12, text="ADDR/INST", fill=col_cm, font=("Helvetica", 7, "bold"))

        # ALU <-> Memory Data Bus
        col_am = "#4ade80" if (alu_active and mem_active) else "#334155"
        canvas.create_line(
            ax1, bus_y2, mx0, bus_y2, fill=col_am, width=3 if col_am != "#334155" else 2, arrow=tk.BOTH
        )
        canvas.create_text((ax1 + mx0) / 2, bus_y2 - 12, text="DATA BUS", fill=col_am, font=("Helvetica", 7, "bold"))

        # CU -> ALU Control Signal
        col_ca = "#facc15" if (cu_active or alu_active) else "#334155"
        ctrl_x = (cx0 + cx1) / 2
        canvas.create_line(ctrl_x, cy1, ctrl_x, ay0, fill=col_ca, width=2, arrow=tk.LAST)
