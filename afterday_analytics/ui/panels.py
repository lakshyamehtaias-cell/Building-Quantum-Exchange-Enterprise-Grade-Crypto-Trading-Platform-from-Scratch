"""
Panel components for the main UI.
"""

import tkinter as tk
from tkinter import ttk
from core.constants import (
    PANEL_BG, BORDER, ACCENT, ACCENT_LIGHT, TEXT, SUBTEXT, CHIP_BG,
    FONT_SMALL, FONT_BOLD, FONT_NORMAL
)


class LeftDataPanel(tk.Frame):
    """Left panel with data fields and insights."""

    def __init__(self, parent, app, **kw):
        super().__init__(parent, bg=PANEL_BG, **kw)
        self.app = app
        self._build_panel()

    def _build_panel(self):
        # Panel Tabs
        hdr = tk.Frame(self, bg=PANEL_BG)
        hdr.pack(fill="x", pady=(6, 0))

        self.app.left_tabs = {}
        for name in ["Attributes", "Metrics", "AI Insights", "Templates", "Slicers", "Hierarchies", "Explanations", "Themes"]:
            btn = tk.Label(hdr, text=name, font=FONT_SMALL, fg=SUBTEXT, bg=PANEL_BG, padx=8, pady=6, cursor="hand2")
            btn.pack(side="left")
            btn.bind("<Button-1>", lambda e, n=name: self.app._switch_left_tab(n))
            self.app.left_tabs[name] = btn

        self.app.left_tabs["Attributes"].config(fg=ACCENT, font=FONT_BOLD)
        ttk.Separator(self, orient="horizontal").pack(fill="x")

        # Source Dropdown
        source_box = tk.Frame(self, bg=CHIP_BG, highlightbackground=BORDER, highlightthickness=1, cursor="hand2")
        source_box.pack(fill="x", padx=8, pady=8)
        self.app.source_label = tk.Label(source_box, text="📂 Import Dataset (Empty)", font=FONT_BOLD, bg=CHIP_BG, fg=TEXT)
        self.app.source_label.pack(side="left", padx=6, pady=6)
        tk.Label(source_box, text="▾", bg=CHIP_BG, fg=SUBTEXT).pack(side="right", padx=6)

        source_box.bind("<Button-1>", lambda e: self.app._on_import_clicked())
        self.app.source_label.bind("<Button-1>", lambda e: self.app._on_import_clicked())

        # Left panel content deck
        self.app.left_content_deck = tk.Frame(self, bg=PANEL_BG)
        self.app.left_content_deck.pack(fill="both", expand=True)

        # View 1: Fields view
        self.app.fields_view_frame = tk.Frame(self.app.left_content_deck, bg=PANEL_BG)
        self.app.fields_view_frame.pack(fill="both", expand=True)

        search = tk.Frame(self.app.fields_view_frame, bg=PANEL_BG, highlightbackground=BORDER, highlightthickness=1)
        search.pack(fill="x", padx=8, pady=(0, 6))
        tk.Label(search, text="🔍", bg=PANEL_BG).pack(side="left", padx=4)
        self.app.search_entry = tk.Entry(search, font=FONT_NORMAL, bd=0, bg=PANEL_BG, fg=TEXT)
        self.app.search_entry.pack(side="left", fill="x", expand=True, pady=3)
        self.app.search_entry.bind("<KeyRelease>", self.app._on_search_keyup)

        # Fields Tree
        tree = ttk.Treeview(self.app.fields_view_frame, show="tree", selectmode="browse")
        tree.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.app.fields_tree = tree
        self.app.fields_tree.bind("<Double-Button-1>", self.app._on_tree_double_click)
        self.app.fields_tree.bind("<Button-3>", self.app._on_tree_right_click)
        self.app.fields_tree.bind("<ButtonPress-1>", self.app._on_tree_press)
        self.app.fields_tree.bind("<B1-Motion>", self.app._on_tree_motion)
        self.app.fields_tree.bind("<ButtonRelease-1>", self.app._on_tree_release)

        # View 2: AI Insights View
        self.app.insights_view_frame = tk.Frame(self.app.left_content_deck, bg=PANEL_BG)
        self.app.insights_text = tk.Text(self.app.insights_view_frame, font=FONT_NORMAL, bg=PANEL_BG, fg=TEXT, wrap="word", bd=0, padx=8, pady=8)
        self.app.insights_text.pack(fill="both", expand=True)
        self.app.insights_text.config(state="disabled")

        # View 3: Templates View
        self.app.templates_view_frame = tk.Frame(self.app.left_content_deck, bg=PANEL_BG)
        self.app.tpl_tree = ttk.Treeview(self.app.templates_view_frame, show="tree", selectmode="browse")
        self.app.tpl_tree.pack(fill="both", expand=True, padx=8, pady=8)
        self.app._generate_template_list()
        self.app.tpl_tree.bind("<Double-Button-1>", self.app._on_template_double_click)

        # View 4: Slicers View
        self.app.slicers_view_frame = tk.Frame(self.app.left_content_deck, bg=PANEL_BG)
        self.app._build_slicer_panel()

        # View 5: Hierarchies View
        self.app.hierarchies_view_frame = tk.Frame(self.app.left_content_deck, bg=PANEL_BG)
        self.app._build_hierarchies_panel()

        # View 6: Explanations View
        self.app.explanations_view_frame = tk.Frame(self.app.left_content_deck, bg=PANEL_BG)
        self.app._build_explanations_panel()

        # View 7: Themes View
        self.app.themes_view_frame = tk.Frame(self.app.left_content_deck, bg=PANEL_BG)
        self.app._build_themes_panel()


class RightInspectorPanel(tk.Frame):
    """Right inspector panel for properties and settings."""

    def __init__(self, parent, app, **kw):
        super().__init__(parent, bg=PANEL_BG, width=280, **kw)
        self.app = app
        self.pack_propagate(False)
        self._build_panel()

    def _build_panel(self):
        # Properties header
        prop_header = tk.Frame(self, bg=PANEL_BG)
        prop_header.pack(fill="x", padx=8, pady=(8, 4))
        tk.Label(prop_header, text="🎨 Properties", font=FONT_BOLD, bg=PANEL_BG, fg=TEXT).pack(side="left")

        # Chart type section
        chart_frame = tk.Frame(self, bg=PANEL_BG)
        chart_frame.pack(fill="x", padx=8, pady=4)
        tk.Label(chart_frame, text="Chart Type:", font=FONT_SMALL, bg=PANEL_BG, fg=SUBTEXT).pack(anchor="w")

        chart_types = ["Bar", "Line", "Area", "Pie", "Scatter", "Table", "Radar", "Funnel",
                       "Bubble", "KPI", "Heatmap", "Treemap", "Waterfall", "Gauge", "Combo"]

        self.app.chart_cells = {}
        chart_grid = tk.Frame(chart_frame, bg=PANEL_BG)
        chart_grid.pack(fill="x", pady=2)

        for i, ct in enumerate(chart_types):
            row = i // 5
            col = i % 5
            active = (ct == self.app.current_chart_type)
            cell = tk.Frame(chart_grid, bg=ACCENT_LIGHT if active else CHIP_BG,
                            highlightbackground=ACCENT if active else BORDER,
                            highlightthickness=1, width=48, height=36)
            cell.grid(row=row, column=col, padx=2, pady=2, sticky="nsew")
            cell.pack_propagate(False)

            lbl = tk.Label(cell, text=ct[:3], font=FONT_SMALL, bg=cell['bg'], fg=ACCENT if active else TEXT)
            lbl.pack(expand=True)

            cell.bind("<Button-1>", lambda e, ct=ct: self.app._on_chart_type_selected(ct))
            lbl.bind("<Button-1>", lambda e, ct=ct: self.app._on_chart_type_selected(ct))
            self.app.chart_cells[ct] = (cell, lbl)

        # Title section
        title_frame = tk.Frame(self, bg=PANEL_BG)
        title_frame.pack(fill="x", padx=8, pady=8)
        tk.Label(title_frame, text="Title:", font=FONT_SMALL, bg=PANEL_BG, fg=SUBTEXT).pack(anchor="w")
        self.app.widget_title_entry = tk.Entry(title_frame, font=FONT_NORMAL, highlightbackground=BORDER, highlightthickness=1, bd=0)
        self.app.widget_title_entry.pack(fill="x", ipady=3)
        self.app.widget_title_entry.insert(0, self.app._get_dynamic_title())
        self.app.widget_title_entry.bind("<KeyRelease>", lambda e: self.app._render_canvas_graphics())

        # Palette section
        palette_frame = tk.Frame(self, bg=PANEL_BG)
        palette_frame.pack(fill="x", padx=8, pady=4)
        tk.Label(palette_frame, text="Color Palette:", font=FONT_SMALL, bg=PANEL_BG, fg=SUBTEXT).pack(anchor="w")

        palette_combo = ttk.Combobox(palette_frame, values=self.app.color_manager.get_all_palettes(),
                                     state="readonly", font=FONT_SMALL, width=20)
        palette_combo.set(self.app.current_theme_name)
        palette_combo.pack(fill="x", pady=2)
        palette_combo.bind("<<ComboboxSelected>>", lambda e: self.app._on_palette_changed(palette_combo.get()))
        self.app.palette_combo = palette_combo

        # Color preview
        preview_frame = tk.Frame(palette_frame, bg=PANEL_BG, height=16)
        preview_frame.pack(fill="x", pady=2)
        self.app.color_preview_frame = preview_frame
        self.app._update_color_preview()

        # Options section
        options_frame = tk.Frame(self, bg=PANEL_BG)
        options_frame.pack(fill="x", padx=8, pady=4)
        tk.Label(options_frame, text="Options:", font=FONT_SMALL, bg=PANEL_BG, fg=SUBTEXT).pack(anchor="w")

        self.app.label_var = tk.BooleanVar(value=self.app.show_data_labels)
        tk.Checkbutton(options_frame, text="Show Data Labels", variable=self.app.label_var,
                       command=self.app._on_label_toggle_changed,
                       bg=PANEL_BG, font=FONT_SMALL, activebackground=PANEL_BG).pack(anchor="w", pady=2)

        # Export button
        export_btn = tk.Label(self, text="📤 Export Chart as PNG", font=FONT_SMALL,
                              bg=ACCENT, fg="white", padx=12, pady=6, cursor="hand2")
        export_btn.pack(padx=8, pady=8)
        export_btn.bind("<Button-1>", lambda e: self.app._on_export_canvas_image())