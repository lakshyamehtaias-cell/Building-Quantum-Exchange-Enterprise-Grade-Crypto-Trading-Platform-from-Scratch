import sys
import matplotlib
matplotlib.use('QtAgg')
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
import pandas as pd
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel

class VisualizationWidget(QWidget):
    """
    Renders high-quality plots (Bar, Column, Line, Area, Pie, Heatmap, Scatter, KPI metric cards).
    Outputs clean responsive canvas objects for PySide6 integration.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.canvas = None

    def render_visual(self, df: pd.DataFrame, vis_type: str, x_axis: str, y_axis: str, title: str = ""):
        # Clear existing layout children
        if self.canvas:
            self.layout.removeWidget(self.canvas)
            self.canvas.deleteLater()
            self.canvas = None
        for i in reversed(range(self.layout.count())):
            widget = self.layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)

        if df is None or df.empty or x_axis not in df.columns or (y_axis not in df.columns and vis_type != "kpi"):
            no_data_lbl = QLabel("Select data fields to generate visual rendering...")
            no_data_lbl.setStyleSheet("color: #888888; font-style: italic;")
            self.layout.addWidget(no_data_lbl)
            return

        # Render KPI visual
        if vis_type == "kpi":
            val = df[x_axis].sum() if pd.api.types.is_numeric_dtype(df[x_axis]) else df[x_axis].count()
            kpi_lbl = QLabel(f"<div style='text-align: center;'><p style='font-size: 14px; color: #888888;'>{title if title else x_axis}</p><p style='font-size: 32px; font-weight: bold; color: #0078d4;'>{val:,.2f}</p></div>")
            self.layout.addWidget(kpi_lbl)
            return

        # Render standard matplotlib charts
        fig = Figure(figsize=(5, 4), dpi=100, facecolor='#252526')
        ax = fig.add_subplot(111)
        ax.set_facecolor('#1e1e1e')
        ax.tick_params(colors='#cccccc', labelsize=8)
        ax.xaxis.label.set_color('#cccccc')
        ax.yaxis.label.set_color('#cccccc')
        ax.spines['bottom'].set_color('#3c3c3c')
        ax.spines['left'].set_color('#3c3c3c')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)

        # Plot styling based on visualization design rules
        color_palette = ['#0078d4', '#107c41', '#f8c015', '#e81123', '#8764b8', '#00b7c3']

        try:
            if vis_type == "bar":
                # Horizontal Bar
                grouped = df.groupby(x_axis)[y_axis].sum().reset_index()
                ax.barh(grouped[x_axis].astype(str), grouped[y_axis], color=color_palette[0], edgecolor='#3c3c3c')
            elif vis_type == "line":
                grouped = df.groupby(x_axis)[y_axis].sum().reset_index()
                ax.plot(grouped[x_axis].astype(str), grouped[y_axis], marker='o', color=color_palette[1], linewidth=2)
            elif vis_type == "area":
                grouped = df.groupby(x_axis)[y_axis].sum().reset_index()
                ax.fill_between(grouped[x_axis].astype(str), grouped[y_axis], color=color_palette[2], alpha=0.4)
                ax.plot(grouped[x_axis].astype(str), grouped[y_axis], color=color_palette[2], linewidth=2)
            elif vis_type == "pie" or vis_type == "donut":
                grouped = df.groupby(x_axis)[y_axis].sum().reset_index()
                wedgeprops = dict(width=0.4, edgecolor='#252526') if vis_type == "donut" else None
                ax.pie(grouped[y_axis], labels=grouped[x_axis].astype(str), colors=color_palette,
                       textprops={'color': '#cccccc', 'fontsize': 8}, wedgeprops=wedgeprops)
            elif vis_type == "scatter":
                ax.scatter(df[x_axis], df[y_axis], color=color_palette[4], alpha=0.7)
            else:
                # Column Chart / Default
                grouped = df.groupby(x_axis)[y_axis].sum().reset_index()
                ax.bar(grouped[x_axis].astype(str), grouped[y_axis], color=color_palette[0], edgecolor='#3c3c3c')

            ax.set_title(title if title else f"{y_axis} by {x_axis}", color='#ffffff', fontsize=10, fontweight='bold')
            fig.tight_layout()

            self.canvas = FigureCanvasQTAgg(fig)
            self.layout.addWidget(self.canvas)
        except Exception as e:
            err_lbl = QLabel(f"Failed to render plot: {str(e)}")
            err_lbl.setStyleSheet("color: #e81123;")
            self.layout.addWidget(err_lbl)
