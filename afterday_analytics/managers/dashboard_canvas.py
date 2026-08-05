"""
Interactive Tkinter Canvas for Dashboard design surface.
Supports drag, resize handles, snap-to-grid, selection rectangles, and z-ordering.
"""

import tkinter as tk
from typing import Dict, List, Optional, Tuple
from managers.dashboard_model import DashboardModel, DashboardObject, VisualReferenceObject


class DashboardCanvas(tk.Canvas):
    """Tkinter Canvas with vector selection handles, grid, and object manipulations."""

    def __init__(self, parent, app, **kwargs):
        super().__init__(parent, bg="#F1F5F9", highlightthickness=0, **kwargs)
        self.app = app
        self.dashboard_model: Optional[DashboardModel] = None
        self.selected_ids: List[str] = []
        self.drag_start_pos: Optional[Tuple[int, int]] = None
        self.active_handle: Optional[str] = None
        self.selection_box: Optional[Tuple[int, int, int, int]] = None

        self.bind("<Button-1>", self._on_mouse_down)
        self.bind("<B1-Motion>", self._on_mouse_drag)
        self.bind("<ButtonRelease-1>", self._on_mouse_up)
        self.bind("<Configure>", self._on_configure)

    def set_dashboard_model(self, model: DashboardModel):
        self.dashboard_model = model
        self.selected_ids.clear()
        self.render()

    def render(self):
        """Redraw canvas background grid, objects, and selection handles."""
        self.delete("all")
        if not self.dashboard_model:
            return

        # Render Grid
        if self.dashboard_model.show_grid:
            grid_sz = self.dashboard_model.grid_size
            w = self.winfo_width() or 1920
            h = self.winfo_height() or 1080
            for x in range(0, w, grid_sz):
                self.create_line(x, 0, x, h, fill="#E2E8F0", tags="grid")
            for y in range(0, h, grid_sz):
                self.create_line(0, y, w, y, fill="#E2E8F0", tags="grid")

        # Render Objects sorted by Z-index
        sorted_objs = sorted(self.dashboard_model.objects.values(), key=lambda o: o.z_index)
        for obj in sorted_objs:
            self._render_object(obj)

        # Render Selection Handles for selected items
        for obj_id in self.selected_ids:
            obj = self.dashboard_model.get_object(obj_id)
            if obj:
                self._render_selection_handles(obj)

    def _render_object(self, obj: DashboardObject):
        x, y, w, h = obj.x, obj.y, obj.width, obj.height
        bg = obj.properties.get("bg_color", "#FFFFFF")
        border = "#0EA5E9" if obj.id in self.selected_ids else obj.properties.get("border_color", "#CBD5E1")
        thickness = 2 if obj.id in self.selected_ids else obj.properties.get("border_width", 1)

        # Draw container box
        self.create_rectangle(
            x, y, x + w, y + h,
            fill=bg, outline=border, width=thickness,
            tags=("dashboard_obj", obj.id)
        )

        # Draw Header/Title
        self.create_rectangle(x, y, x + w, y + 26, fill="#F8FAFC", outline=border, tags=("dashboard_obj", obj.id))
        self.create_text(
            x + 8, y + 13, text=f"{'🔒 ' if obj.locked else ''}{obj.title}",
            anchor="w", font=("Segoe UI", 9, "bold"), fill="#0F172A", tags=("dashboard_obj", obj.id)
        )

        # Render worksheet visualization inside reference object
        if isinstance(obj, VisualReferenceObject):
            ws = self.app.worksheet_manager.worksheets.get(obj.worksheet_id)
            if ws:
                content_text = f"📊 Visual: {ws.name}\nType: {ws.chart_type}\nX: {', '.join(ws.selected_x_fields or ['None'])}\nY: {', '.join(ws.selected_y_fields or ['None'])}"
            else:
                content_text = "⚠️ Worksheet reference missing"
            self.create_text(
                x + w // 2, y + h // 2,
                text=content_text, font=("Segoe UI", 9), fill="#475569", justify="center", tags=("dashboard_obj", obj.id)
            )

    def _render_selection_handles(self, obj: DashboardObject):
        x, y, w, h = obj.x, obj.y, obj.width, obj.height
        sz = 6
        handles = [
            (x, y, "nw"), (x + w // 2, y, "n"), (x + w, y, "ne"),
            (x + w, y + h // 2, "e"), (x + w, y + h, "se"),
            (x + w // 2, y + h, "s"), (x, y + h, "sw"), (x, y + h // 2, "w")
        ]
        for hx, hy, cursor in handles:
            self.create_rectangle(
                hx - sz, hy - sz, hx + sz, hy + sz,
                fill="#0EA5E9", outline="#FFFFFF", width=1,
                tags=("handle", obj.id, cursor)
            )

    def _on_mouse_down(self, event):
        if not self.dashboard_model:
            return
        x, y = event.x, event.y
        clicked_items = self.find_withtag("current")
        if clicked_items:
            tags = self.gettags(clicked_items[0])
            if "handle" in tags:
                self.active_handle = tags[2]
                self.drag_start_pos = (x, y)
                return
            if "dashboard_obj" in tags:
                obj_id = tags[1]
                if event.state & 0x0001:  # Shift Key
                    if obj_id in self.selected_ids:
                        self.selected_ids.remove(obj_id)
                    else:
                        self.selected_ids.append(obj_id)
                else:
                    if obj_id not in self.selected_ids:
                        self.selected_ids = [obj_id]
                self.drag_start_pos = (x, y)
                self.render()
                return

        self.selected_ids.clear()
        self.drag_start_pos = (x, y)
        self.render()

    def _on_mouse_drag(self, event):
        if not self.dashboard_model or not self.drag_start_pos:
            return
        dx = event.x - self.drag_start_pos[0]
        dy = event.y - self.drag_start_pos[1]

        if self.active_handle and self.selected_ids:
            obj = self.dashboard_model.get_object(self.selected_ids[0])
            if obj and not obj.locked:
                if "e" in self.active_handle:
                    obj.width = max(50, obj.width + dx)
                if "s" in self.active_handle:
                    obj.height = max(50, obj.height + dy)
                self.drag_start_pos = (event.x, event.y)
                self.render()
            return

        if self.selected_ids:
            for obj_id in self.selected_ids:
                obj = self.dashboard_model.get_object(obj_id)
                if obj and not obj.locked:
                    obj.x += dx
                    obj.y += dy
                    if self.dashboard_model.snap_to_grid:
                        gs = self.dashboard_model.grid_size
                        obj.x = round(obj.x / gs) * gs
                        obj.y = round(obj.y / gs) * gs
            self.drag_start_pos = (event.x, event.y)
            self.render()

    def _on_mouse_up(self, event):
        self.drag_start_pos = None
        self.active_handle = None

    def _on_configure(self, event):
        self.render()