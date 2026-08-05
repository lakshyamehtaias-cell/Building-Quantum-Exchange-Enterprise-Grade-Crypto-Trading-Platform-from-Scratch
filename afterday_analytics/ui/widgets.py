"""
Reusable UI Widgets.
"""

import tkinter as tk
from tkinter import ttk
from core.constants import (
    NAV_BG, NAV_HOVER, ACCENT, ACCENT_LIGHT, BORDER, SUBTEXT,
    PANEL_BG, FONT_SMALL, FONT_BOLD, CHIP_BG
)


class NavRailIcon(tk.Frame):
    """Left navigation bar icon button."""

    def __init__(self, master, glyph: str, tooltip: str = None,
                 active: bool = False, command=None, **kw):
        super().__init__(master, bg=NAV_BG, width=48, height=44, **kw)
        self.pack_propagate(False)
        self.command = command
        self._active = active

        self.indicator = tk.Frame(self, bg=ACCENT if active else NAV_BG, width=3)
        self.indicator.pack(side="left", fill="y")

        self.lbl = tk.Label(
            self,
            text=glyph,
            font=("Segoe UI", 12),
            bg=NAV_BG,
            fg="white" if active else "#94A3B8",
            cursor="hand2",
        )
        self.lbl.pack(fill="both", expand=True)

        for w in (self, self.lbl):
            w.bind("<Enter>", lambda e: self._on_hover(True))
            w.bind("<Leave>", lambda e: self._on_hover(False))
            w.bind("<Button-1>", lambda e: self.command() if self.command else None)

    def _on_hover(self, hovering: bool):
        if not self._active:
            bg = NAV_HOVER if hovering else NAV_BG
            self.configure(bg=bg)
            self.lbl.configure(bg=bg)


class DropZoneBox(tk.Frame):
    """Modern field drop container used in the query builder bar."""

    def __init__(self, master, label_text: str, chip_text=None, **kw):
        clear_cmd = kw.pop("clear_cmd", None)
        multi_mode = kw.pop("multi_mode", False)
        super().__init__(master, bg=PANEL_BG, highlightbackground=BORDER,
                        highlightthickness=1, **kw)

        hdr = tk.Frame(self, bg=PANEL_BG)
        hdr.pack(fill="x", padx=6, pady=(4, 2))
        tk.Label(hdr, text=label_text, font=FONT_SMALL, bg=PANEL_BG, fg=SUBTEXT).pack(side="left")
        if multi_mode:
            tk.Label(hdr, text="+", font=FONT_BOLD, bg=PANEL_BG, fg=ACCENT, cursor="hand2").pack(side="right")

        body = tk.Frame(self, bg=PANEL_BG)
        body.pack(fill="x", padx=6, pady=(0, 4))

        if chip_text:
            if isinstance(chip_text, list):
                for ct in chip_text:
                    chip = tk.Frame(body, bg=ACCENT_LIGHT, highlightbackground=ACCENT, highlightthickness=1)
                    chip.pack(side="left", padx=2)
                    tk.Label(chip, text=f" {ct} ", font=FONT_SMALL, bg=ACCENT_LIGHT, fg=ACCENT).pack(side="left")
                    close_lbl = tk.Label(chip, text="✕ ", font=FONT_SMALL, bg=ACCENT_LIGHT, fg=SUBTEXT, cursor="hand2")
                    close_lbl.pack(side="right")
                    if clear_cmd:
                        close_lbl.bind("<Button-1>", lambda e, c=ct: clear_cmd(c))
            else:
                chip = tk.Frame(body, bg=ACCENT_LIGHT, highlightbackground=ACCENT, highlightthickness=1)
                chip.pack(side="left", padx=2)
                tk.Label(chip, text=f" {chip_text} ", font=FONT_SMALL, bg=ACCENT_LIGHT, fg=ACCENT).pack(side="left")
                close_lbl = tk.Label(chip, text="✕ ", font=FONT_SMALL, bg=ACCENT_LIGHT, fg=SUBTEXT, cursor="hand2")
                close_lbl.pack(side="right")
                if clear_cmd:
                    close_lbl.bind("<Button-1>", lambda e: clear_cmd())
        else:
            tk.Label(body, text="+ Drag/Assign Field", font=FONT_SMALL, bg=PANEL_BG, fg="#94A3B8").pack(anchor="w")