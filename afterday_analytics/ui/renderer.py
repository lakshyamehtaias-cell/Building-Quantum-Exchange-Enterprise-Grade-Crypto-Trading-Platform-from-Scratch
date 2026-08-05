"""
Chart rendering logic.
"""

import math
import random
import tkinter as tk
from typing import List, Tuple, Dict, Any


class ChartRenderer:
    """Renders charts on the canvas."""

    def __init__(self, canvas, app):
        self.canvas = canvas
        self.app = app
        self._chart_hit_boxes = []
        self._drill_hit_boxes = []

    def render(self, data: List[Tuple[str, float]], chart_type: str,
               x: int, y: int, w: int, h: int, colors: List[str]) -> None:
        """Render the chart based on type."""
        self._chart_hit_boxes = []
        self._drill_hit_boxes = []

        if chart_type == "Bar":
            self._render_bar_chart(x, y, w, h, data, colors)
        elif chart_type == "Line":
            self._render_line_area_chart(x, y, w, h, data, False)
        elif chart_type == "Area":
            self._render_line_area_chart(x, y, w, h, data, True)
        elif chart_type == "Pie":
            self._render_pie_chart(x, y, w, h, data, colors)
        elif chart_type == "Scatter":
            self._render_scatter_chart(x, y, w, h, data)
        elif chart_type == "Table":
            self._render_table_chart(x, y, w, h, data)
        elif chart_type == "Radar":
            self._draw_radar_chart(x, y, w, h, data)
        elif chart_type == "Funnel":
            self._draw_funnel_chart(x, y, w, h, data)
        elif chart_type == "Bubble":
            self._draw_bubble_chart(x, y, w, h, data)
        elif chart_type == "KPI":
            self._draw_kpi_grid_chart(x, y, w, h, data)
        elif chart_type == "Heatmap":
            self._draw_heatmap_chart(x, y, w, h, data)
        elif chart_type == "Treemap":
            self._draw_treemap_chart(x, y, w, h, data)
        elif chart_type == "Waterfall":
            self._draw_waterfall_chart(x, y, w, h, data)
        elif chart_type == "Gauge":
            self._draw_gauge_chart(x, y, w, h, data)
        elif chart_type == "Combo":
            self._draw_combo_chart(x, y, w, h, data)
        else:
            self._render_bar_chart(x, y, w, h, data, colors)

    def _render_bar_chart(self, x, y, w, h, data, colors):
        """Render a bar chart."""
        if not data:
            return

        max_val = max(v for _, v in data) if data else 1
        bar_width = min(50, w / len(data) * 0.7)
        gap = (w - bar_width * len(data)) / (len(data) + 1)

        for i, (label, val) in enumerate(data):
            bar_height = (val / max_val) * h * 0.8 if max_val > 0 else 0
            bar_x = x + gap + i * (bar_width + gap)
            bar_y = y + h - bar_height - 20

            color = colors[i % len(colors)]
            self.canvas.create_rectangle(bar_x, bar_y, bar_x + bar_width, y + h - 20,
                                        fill=color, outline=color, tags="chart_element")

            self.canvas.create_text(bar_x + bar_width/2, y + h - 5,
                                   text=label[:15], font=("Segoe UI", 8), fill="#64748B",
                                   angle=90 if len(label) > 10 else 0)

            if self.app.show_data_labels:
                self.canvas.create_text(bar_x + bar_width/2, bar_y - 10,
                                       text=f"{val:,.0f}", font=("Segoe UI", 8), fill="#0F172A")

            self._drill_hit_boxes.append((bar_x, bar_y, bar_width, bar_height, label, val))

    def _render_line_area_chart(self, x, y, w, h, data, is_area):
        """Render a line or area chart."""
        if len(data) < 2:
            return

        max_val = max(v for _, v in data) if data else 1
        points = []

        for i, (label, val) in enumerate(data):
            px = x + (i / max(1, len(data) - 1)) * w
            py = y + h - 20 - (val / max_val) * h * 0.8
            points.append((px, py))

        if len(points) > 1:
            for i in range(len(points) - 1):
                self.canvas.create_line(points[i][0], points[i][1], points[i+1][0], points[i+1][1],
                                       fill="#2563EB", width=3, tags="chart_element")

            if is_area:
                area_points = []
                for px, py in points:
                    area_points.extend([px, py])
                area_points.extend([points[-1][0], y + h - 20, points[0][0], y + h - 20])
                self.canvas.create_polygon(area_points, fill="#2563EB40", outline="", tags="chart_element")

            for i, (label, val) in enumerate(data):
                px, py = points[i]
                self.canvas.create_text(px, y + h - 5, text=label[:12], font=("Segoe UI", 8), fill="#64748B")
                if self.app.show_data_labels:
                    self.canvas.create_text(px, py - 10, text=f"{val:,.0f}", font=("Segoe UI", 8), fill="#0F172A")

    def _render_pie_chart(self, x, y, w, h, data, colors):
        """Render a pie chart."""
        if not data:
            return

        total = sum(v for _, v in data)
        if total == 0:
            return

        start_angle = 0
        radius = min(w, h) // 2 - 20

        for i, (label, val) in enumerate(data):
            angle = (val / total) * 360
            color = colors[i % len(colors)]

            self.canvas.create_arc(x - radius, y - radius, x + radius, y + radius,
                                  start=start_angle, extent=angle, fill=color, outline="white", width=2,
                                  tags="chart_element")

            mid_angle = start_angle + angle / 2
            label_x = x + (radius * 0.7) * math.cos(math.radians(mid_angle))
            label_y = y + (radius * 0.7) * math.sin(math.radians(mid_angle))
            self.canvas.create_text(label_x, label_y, text=f"{val:,.0f}", font=("Segoe UI", 8), fill="white")

            start_angle += angle

    def _render_scatter_chart(self, x, y, w, h, data):
        """Render a scatter chart."""
        if not data:
            return

        max_val = max(v for _, v in data) if data else 1
        point_size = 8

        for i, (label, val) in enumerate(data):
            px = x + (i / max(1, len(data) - 1)) * w
            py = y + h - 20 - (val / max_val) * h * 0.8

            self.canvas.create_oval(px - point_size, py - point_size, px + point_size, py + point_size,
                                   fill="#2563EB", outline="white", width=2, tags="chart_element")
            if self.app.show_data_labels:
                self.canvas.create_text(px, py - point_size - 10, text=f"{val:,.0f}",
                                       font=("Segoe UI", 8), fill="#0F172A")

    def _render_table_chart(self, x, y, w, h, data):
        """Render a table chart."""
        if not data:
            return

        row_height = 25
        col_width = w // 2

        self.canvas.create_rectangle(x, y, x + col_width, y + row_height, fill="#EFF6FF", outline="#E2E8F0")
        self.canvas.create_text(x + col_width/2, y + row_height/2, text="Category", font=("Segoe UI", 9, "bold"), fill="#0F172A")
        self.canvas.create_rectangle(x + col_width, y, x + 2*col_width, y + row_height, fill="#EFF6FF", outline="#E2E8F0")
        self.canvas.create_text(x + 3*col_width/2, y + row_height/2, text="Value", font=("Segoe UI", 9, "bold"), fill="#0F172A")

        for i, (label, val) in enumerate(data[:10]):
            row_y = y + (i + 1) * row_height
            self.canvas.create_rectangle(x, row_y, x + col_width, row_y + row_height, fill="#FFFFFF", outline="#E2E8F0")
            self.canvas.create_text(x + col_width/2, row_y + row_height/2, text=label[:20],
                                   font=("Segoe UI", 9), fill="#0F172A")
            self.canvas.create_rectangle(x + col_width, row_y, x + 2*col_width, row_y + row_height,
                                        fill="#FFFFFF", outline="#E2E8F0")
            self.canvas.create_text(x + 3*col_width/2, row_y + row_height/2, text=f"{val:,.0f}",
                                   font=("Segoe UI", 9), fill="#0F172A")

    def _draw_radar_chart(self, x, y, w, h, data):
        """Render a radar chart."""
        if len(data) < 3:
            return

        max_val = max(v for _, v in data) if data else 1
        center_x = x + w//2
        center_y = y + h//2
        radius = min(w, h) // 2 - 20
        n = len(data)

        points = []
        for i, (label, val) in enumerate(data):
            angle = 2 * math.pi * i / n - math.pi/2
            r = (val / max_val) * radius
            px = center_x + r * math.cos(angle)
            py = center_y + r * math.sin(angle)
            points.append((px, py))

        if points:
            for i in range(n):
                self.canvas.create_line(center_x, center_y, points[i][0], points[i][1], fill="#E2E8F0", width=1)
            for i in range(n):
                next_i = (i + 1) % n
                self.canvas.create_line(points[i][0], points[i][1], points[next_i][0], points[next_i][1],
                                       fill="#2563EB", width=2, tags="chart_element")

            for i, (label, val) in enumerate(data):
                angle = 2 * math.pi * i / n - math.pi/2
                px = center_x + (radius + 15) * math.cos(angle)
                py = center_y + (radius + 15) * math.sin(angle)
                self.canvas.create_text(px, py, text=label[:10], font=("Segoe UI", 8), fill="#64748B")

    def _draw_funnel_chart(self, x, y, w, h, data):
        """Render a funnel chart."""
        if not data:
            return

        max_val = max(v for _, v in data) if data else 1
        segment_height = h / len(data)
        colors = self.app.current_theme or ["#2563EB", "#3B82F6", "#60A5FA", "#93C5FD", "#BFDBFE"]

        for i, (label, val) in enumerate(data):
            ratio = val / max_val if max_val > 0 else 0
            seg_width = w * ratio
            seg_x = x + (w - seg_width) / 2
            seg_y = y + i * segment_height

            color = colors[i % len(colors)]
            self.canvas.create_rectangle(seg_x, seg_y, seg_x + seg_width, seg_y + segment_height,
                                        fill=color, outline="white", width=1, tags="chart_element")

            if self.app.show_data_labels:
                self.canvas.create_text(x + w//2, seg_y + segment_height//2,
                                       text=f"{label[:15]}: {val:,.0f}", font=("Segoe UI", 8), fill="white")

    def _draw_bubble_chart(self, x, y, w, h, data):
        """Render a bubble chart."""
        if not data:
            return

        max_val = max(v for _, v in data) if data else 1
        colors = self.app.current_theme or ["#2563EB", "#3B82F6", "#60A5FA", "#93C5FD", "#BFDBFE"]

        for i, (label, val) in enumerate(data):
            size = 10 + (val / max_val) * 30
            px = x + (i / max(1, len(data) - 1)) * w
            py = y + h//2 + random.randint(-30, 30)

            color = colors[i % len(colors)]
            self.canvas.create_oval(px - size/2, py - size/2, px + size/2, py + size/2,
                                   fill=color, outline="white", width=2, tags="chart_element")

            if self.app.show_data_labels:
                self.canvas.create_text(px, py - size/2 - 10, text=f"{val:,.0f}",
                                       font=("Segoe UI", 8), fill="#0F172A")

    def _draw_kpi_grid_chart(self, x, y, w, h, data):
        """Render a KPI grid chart."""
        if not data:
            return

        cols = 3
        rows = (len(data) + cols - 1) // cols
        cell_w = w / cols
        cell_h = min(h / max(1, rows), 80)
        colors = self.app.current_theme or ["#2563EB", "#3B82F6", "#60A5FA"]

        for i, (label, val) in enumerate(data[:9]):
            row = i // cols
            col = i % cols
            cx = x + col * cell_w + cell_w/2
            cy = y + row * cell_h + cell_h/2

            color = colors[i % len(colors)]
            self.canvas.create_rectangle(x + col * cell_w + 5, y + row * cell_h + 5,
                                        x + (col+1) * cell_w - 5, y + (row+1) * cell_h - 5,
                                        fill="#FFFFFF", outline="#E2E8F0", width=1)
            self.canvas.create_text(cx, cy - 12, text=label[:15], font=("Segoe UI", 8), fill="#64748B")
            self.canvas.create_text(cx, cy + 12, text=f"{val:,.0f}", font=("Segoe UI", 14, "bold"), fill=color)

    def _draw_heatmap_chart(self, x, y, w, h, data):
        """Render a heatmap chart."""
        if not data:
            return

        max_val = max(v for _, v in data) if data else 1
        cell_w = w / len(data)

        for i, (label, val) in enumerate(data):
            intensity = val / max_val if max_val > 0 else 0
            color_val = int(255 * intensity)
            color = f"#{color_val:02x}80{255 - color_val:02x}"

            cx = x + i * cell_w + cell_w/2
            cy = y + h/2

            self.canvas.create_rectangle(x + i * cell_w, y, x + (i+1) * cell_w, y + h,
                                        fill=color, outline="white", width=1, tags="chart_element")
            self.canvas.create_text(cx, cy, text=f"{val:,.0f}", font=("Segoe UI", 8),
                                   fill="white" if intensity > 0.5 else "#0F172A")

    def _draw_treemap_chart(self, x, y, w, h, data):
        """Render a treemap chart."""
        if not data:
            return

        total = sum(v for _, v in data)
        if total == 0:
            return

        colors = self.app.current_theme or ["#2563EB", "#3B82F6", "#60A5FA", "#93C5FD", "#BFDBFE"]

        for i, (label, val) in enumerate(data[:10]):
            ratio = val / total
            area = ratio * w * h
            size = math.sqrt(area)

            px = x + (i % 3) * (w / 3)
            py = y + (i // 3) * (h / 3)

            color = colors[i % len(colors)]
            self.canvas.create_rectangle(px, py, px + w/3 - 2, py + h/3 - 2,
                                        fill=color, outline="white", width=1, tags="chart_element")
            self.canvas.create_text(px + w/6, py + h/6, text=f"{label[:12]}\n{val:,.0f}",
                                   font=("Segoe UI", 8), fill="white")

    def _draw_waterfall_chart(self, x, y, w, h, data):
        """Render a waterfall chart."""
        if not data:
            return

        cumulative = 0
        max_val = max(v for _, v in data) if data else 1

        bar_width = min(40, w / (len(data) + 1))
        colors = self.app.current_theme or ["#2563EB", "#3B82F6", "#60A5FA"]

        for i, (label, val) in enumerate(data):
            bar_x = x + 20 + i * (bar_width + 5)
            bar_height = (val / max_val) * h * 0.6

            if i == 0:
                bar_y = y + h - 20 - bar_height
            else:
                bar_y = y + h - 20 - cumulative - bar_height
                cumulative += bar_height

            color = colors[i % len(colors)]
            self.canvas.create_rectangle(bar_x, bar_y, bar_x + bar_width, bar_y + bar_height,
                                        fill=color, outline="white", width=1, tags="chart_element")
            self.canvas.create_text(bar_x + bar_width/2, y + h - 5, text=label[:10],
                                   font=("Segoe UI", 8), fill="#64748B")

    def _draw_gauge_chart(self, x, y, w, h, data):
        """Render a gauge chart."""
        if not data:
            return

        center_x = x + w//2
        center_y = y + h//2 + 20
        radius = min(w, h) // 2 - 40

        self.canvas.create_arc(center_x - radius, center_y - radius,
                              center_x + radius, center_y + radius,
                              start=180, extent=180, fill="#E2E8F0", outline="", width=0)

        max_val = max(v for _, v in data) if data else 1
        colors = self.app.current_theme or ["#2563EB", "#3B82F6", "#60A5FA"]

        for i, (label, val) in enumerate(data[:3]):
            extent = (val / max_val) * 180
            color = colors[i % len(colors)]
            self.canvas.create_arc(center_x - radius, center_y - radius,
                                  center_x + radius, center_y + radius,
                                  start=180, extent=extent, fill=color, outline="")

            angle = math.radians(180 - extent)
            needle_x = center_x + (radius - 20) * math.cos(angle)
            needle_y = center_y + (radius - 20) * math.sin(angle)
            self.canvas.create_line(center_x, center_y, needle_x, needle_y, fill="#0F172A", width=3)

            self.canvas.create_text(center_x, center_y - radius - 20,
                                   text=f"{label[:10]}: {val:,.0f}",
                                   font=("Segoe UI", 9), fill="#0F172A")
            break

    def _draw_combo_chart(self, x, y, w, h, data):
        """Render a combo chart (bars + line)."""
        if len(data) < 2:
            return

        half = len(data) // 2
        colors = self.app.current_theme or ["#2563EB", "#3B82F6"]

        if half > 0:
            bar_data = data[:half]
            max_val = max(v for _, v in bar_data) if bar_data else 1
            bar_width = min(30, w / len(data) * 0.4)
            gap = (w - bar_width * len(data)) / (len(data) + 1)

            for i, (label, val) in enumerate(bar_data):
                bar_height = (val / max_val) * h * 0.7
                bar_x = x + gap + i * (bar_width + gap)
                bar_y = y + h - 20 - bar_height

                self.canvas.create_rectangle(bar_x, bar_y, bar_x + bar_width, y + h - 20,
                                            fill=colors[i % len(colors)], outline="", tags="chart_element")
                self.canvas.create_text(bar_x + bar_width/2, y + h - 5, text=label[:8],
                                       font=("Segoe UI", 8), fill="#64748B")

        if len(data) > half:
            line_data = data[half:]
            max_val = max(v for _, v in line_data) if line_data else 1
            points = []

            for i, (label, val) in enumerate(line_data):
                idx = half + i
                px = x + gap + (idx + 0.5) * (bar_width + gap)
                py = y + h - 20 - (val / max_val) * h * 0.7
                points.append((px, py))

            if len(points) > 1:
                for i in range(len(points) - 1):
                    self.canvas.create_line(points[i][0], points[i][1], points[i+1][0], points[i+1][1],
                                           fill="#06B6D4", width=3, tags="chart_element")

                for i, (label, val) in enumerate(line_data):
                    px, py = points[i]
                    self.canvas.create_text(px, y + h - 5, text=label[:8],
                                           font=("Segoe UI", 8), fill="#64748B")
                    if self.app.show_data_labels:
                        self.canvas.create_text(px, py - 10, text=f"{val:,.0f}",
                                               font=("Segoe UI", 8), fill="#0F172A")

    def get_hit_boxes(self):
        """Get the chart hit boxes for interaction."""
        return self._chart_hit_boxes

    def get_drill_hit_boxes(self):
        """Get the drill hit boxes for drill-down."""
        return self._drill_hit_boxes