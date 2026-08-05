"""
Dashboard Editor Ribbon & Formatting Tools for Afterday Analytics.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional
from managers.dashboard_model import KPICardObject, VisualReferenceObject, DashboardObject


class DashboardEditor(tk.Frame):
    """Ribbon toolbar and editor container for Dashboard management."""

    def __init__(self, parent, app):
        super().__init__(parent, bg="#F8FAFC")
        self.app = app
        self._build_ribbon()

    def _build_ribbon(self):
        ribbon = ttk.Notebook(self)
        ribbon.pack(fill="x", side="top")

        # Tab 1: Insert
        insert_tab = tk.Frame(ribbon, bg="#FFFFFF", height=60)
        ribbon.add(insert_tab, text="Insert")
        self._build_insert_tab(insert_tab)

        # Tab 2: Arrange
        arrange_tab = tk.Frame(ribbon, bg="#FFFFFF", height=60)
        ribbon.add(arrange_tab, text="Arrange")
        self._build_arrange_tab(arrange_tab)

        # Tab 3: Layout & View
        layout_tab = tk.Frame(ribbon, bg="#FFFFFF", height=60)
        ribbon.add(layout_tab, text="Layout & View")
        self._build_layout_tab(layout_tab)

    def _build_insert_tab(self, frame):
        for lbl, icon, cmd in [
            ("Worksheet Ref", "📊", self._insert_worksheet_ref),
            ("KPI Card", "🔢", self._insert_kpi_card),
            ("Text Box", "📝", lambda: self._insert_generic("text")),
            ("Image", "🖼️", lambda: self._insert_generic("image")),
            ("Shape", "🔷", lambda: self._insert_generic("shape")),
            ("Button", "🔘", lambda: self._insert_generic("button")),
        ]:
            b = tk.Button(frame, text=f"{icon}\n{lbl}", font=("Segoe UI", 8), bg="#F1F5F9", relief="flat", command=cmd)
            b.pack(side="left", padx=4, pady=4)

    def _build_arrange_tab(self, frame):
        for lbl, cmd in [
            ("Align Left", lambda: self._align_selected("left")),
            ("Align Center", lambda: self._align_selected("center")),
            ("Align Right", lambda: self._align_selected("right")),
            ("Bring Front", lambda: self._change_z_order("front")),
            ("Send Back", lambda: self._change_z_order("back")),
            ("Delete", self._delete_selected),
        ]:
            b = tk.Button(frame, text=lbl, font=("Segoe UI", 8), bg="#F1F5F9", relief="flat", command=cmd)
            b.pack(side="left", padx=2, pady=4)

    def _build_layout_tab(self, frame):
        snap_var = tk.BooleanVar(value=True)
        grid_var = tk.BooleanVar(value=True)

        tk.Checkbutton(frame, text="Snap to Grid", variable=snap_var, command=lambda: self._toggle_snap(snap_var.get()), bg="#FFFFFF").pack(side="left", padx=8)
        tk.Checkbutton(frame, text="Show Grid", variable=grid_var, command=lambda: self._toggle_grid(grid_var.get()), bg="#FFFFFF").pack(side="left", padx=8)

    def _insert_worksheet_ref(self):
        active_db = self.app.dashboard_manager.get_active_dashboard()
        active_ws = self.app.worksheet_manager.get_active_worksheet()
        if active_db and active_ws:
            ref_obj = VisualReferenceObject(worksheet_id=active_ws.id, visual_id="main_chart", title=f"Ref: {active_ws.name}")
            active_db.add_object(ref_obj)
            self.app.dashboard_canvas.render()

    def _insert_kpi_card(self):
        active_db = self.app.dashboard_manager.get_active_dashboard()
        if active_db:
            kpi = KPICardObject(metric_name="Total Revenue", value="$1,240,500", target="$1,000,000")
            active_db.add_object(kpi)
            self.app.dashboard_canvas.render()

    def _insert_generic(self, obj_type: str):
        active_db = self.app.dashboard_manager.get_active_dashboard()
        if active_db:
            obj = DashboardObject(obj_type=obj_type, title=f"New {obj_type.capitalize()}")
            active_db.add_object(obj)
            self.app.dashboard_canvas.render()

    def _align_selected(self, mode: str):
        canvas = self.app.dashboard_canvas
        db = canvas.dashboard_model
        if not db or len(canvas.selected_ids) < 2:
            return
        objs = [db.get_object(oid) for oid in canvas.selected_ids if db.get_object(oid)]
        if mode == "left":
            min_x = min(o.x for o in objs)
            for o in objs: o.x = min_x
        elif mode == "center":
            avg_center = sum(o.x + o.width // 2 for o in objs) // len(objs)
            for o in objs: o.x = avg_center - o.width // 2
        elif mode == "right":
            max_r = max(o.x + o.width for o in objs)
            for o in objs: o.x = max_r - o.width
        canvas.render()

    def _change_z_order(self, action: str):
        canvas = self.app.dashboard_canvas
        db = canvas.dashboard_model
        if not db or not canvas.selected_ids:
            return
        for oid in canvas.selected_ids:
            obj = db.get_object(oid)
            if obj:
                obj.z_index = obj.z_index + 10 if action == "front" else max(0, obj.z_index - 10)
        canvas.render()

    def _delete_selected(self):
        canvas = self.app.dashboard_canvas
        db = canvas.dashboard_model
        if not db:
            return
        for oid in list(canvas.selected_ids):
            db.remove_object(oid)
        canvas.selected_ids.clear()
        canvas.render()

    def _toggle_snap(self, val: bool):
        if self.app.dashboard_canvas.dashboard_model:
            self.app.dashboard_canvas.dashboard_model.snap_to_grid = val

    def _toggle_grid(self, val: bool):
        if self.app.dashboard_canvas.dashboard_model:
            self.app.dashboard_canvas.dashboard_model.show_grid = val
            self.app.dashboard_canvas.render()