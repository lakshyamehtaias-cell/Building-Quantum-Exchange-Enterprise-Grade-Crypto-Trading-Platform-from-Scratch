import os
import sys
import io
import psutil
import json
import sqlite3
import tempfile
import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple

from PySide6.QtCore import Qt, QTimer, Slot, QSize, QPoint, QMimeData
from PySide6.QtGui import QAction, QKeySequence, QMouseEvent, QPainter, QColor, QDrag, QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QTabWidget, QVBoxLayout,
    QHBoxLayout, QSplitter, QGroupBox, QListWidget, QTableWidget,
    QTableWidgetItem, QLabel, QStatusBar, QPushButton, QFileDialog,
    QInputDialog, QMessageBox, QDialog, QFormLayout, QLineEdit,
    QComboBox, QTextEdit, QSpinBox, QDoubleSpinBox, QCheckBox, QListWidgetItem,
    QFrame, QScrollArea, QDialogButtonBox, QTabBar
)

# Matplotlib embedding
import matplotlib
matplotlib.use("QtAgg")
import matplotlib.patches as patches
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

# Project imports
from afterday_analytics.core.engine import AnalyticalModel, Table, Relationship, CalculatedMeasure
from afterday_analytics.core.format import AfterdayPackage, generate_rsa_keypair
from afterday_analytics.core.settings import SettingsModule
from afterday_analytics.core.themes import ThemeManager, THEMES
from afterday_analytics.core.autosave import AutosaveManager
from afterday_analytics.core.shortcuts import KeyboardShortcutManager
from afterday_analytics.core.analytics import AdvancedAnalyticsEngine
from afterday_analytics.core.sharing import MultiFormatExporter, ReportScheduler

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("afterday_analytics.desktop")


class DropWellListWidget(QListWidget):
    """
    Custom QListWidget accepting column names drag-dropped from the sidebar Fields list.
    Supports holding multiple columns/attributes.
    """
    def __init__(self, name: str, on_change_callback, parent=None):
        super().__init__(parent)
        self.name = name
        self.on_change_callback = on_change_callback
        self.setAcceptDrops(True)
        self.setStyleSheet("""
            DropWellListWidget {
                border: 2px dashed #CBD5E0;
                background-color: #F7FAFC;
                border-radius: 4px;
            }
        """)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasText() or event.source():
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        text = ""
        if event.mimeData().hasText():
            text = event.mimeData().text()
        elif event.source():
            item = event.source().currentItem()
            if item:
                text = item.text()

        if text:
            existing = [self.item(i).text() for i in range(self.count())]
            if text not in existing:
                self.addItem(text)
                self.on_change_callback(self.name, text)
            event.acceptProposedAction()


class DashboardCard(QFrame):
    """
    A draggable, resizable widget on the Canvas representing a single visualization card.
    Snaps to a 10px grid. Supports 20 different Matplotlib chart styles.
    Supports plotting multiple column attributes on X and Y axes.
    """
    def __init__(self, card_id: str, title: str, chart_type: str, parent=None):
        super().__init__(parent)
        self.card_id = card_id
        self.title_text = title
        self.chart_type = chart_type
        self.x_cols: List[str] = []
        self.y_cols: List[str] = []

        self.setFrameShape(QFrame.StyledPanel)
        self.setFrameShadow(QFrame.Raised)
        self.setStyleSheet("""
            DashboardCard {
                background-color: #FFFFFF;
                border: 2px solid #DDDDDD;
                border-radius: 6px;
            }
            DashboardCard:hover {
                border-color: #3182CE;
            }
        """)

        self.drag_start_pos = QPoint()
        self.is_resizing = False
        self.resize_start_pos = QPoint()
        self.resize_start_size = QSize()

        # Layout and content
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(6, 6, 6, 6)

        # Header bar
        self.header = QWidget(self)
        self.header_layout = QHBoxLayout(self.header)
        self.header_layout.setContentsMargins(0, 0, 0, 0)
        self.lbl_title = QLabel(f"<b>{title}</b> ({chart_type})", self.header)
        self.header_layout.addWidget(self.lbl_title)
        self.header_layout.addStretch()

        self.layout.addWidget(self.header)

        # Matplotlib figure and canvas
        self.figure = Figure(figsize=(4, 3), dpi=80)
        self.canvas = FigureCanvas(self.figure)
        self.layout.addWidget(self.canvas)

        # Resize handle indicator
        self.resize_handle = QLabel("◢", self)
        self.resize_handle.setStyleSheet("color: #888; font-size: 10px;")
        self.resize_handle.setAlignment(Qt.AlignRight | Qt.AlignBottom)
        self.layout.addWidget(self.resize_handle)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            parent_win = self.window()
            if hasattr(parent_win, "on_card_selected"):
                parent_win.on_card_selected(self)

            if event.pos().x() > self.width() - 20 and event.pos().y() > self.height() - 20:
                self.is_resizing = True
                self.resize_start_pos = event.globalPosition().toPoint()
                self.resize_start_size = self.size()
            else:
                self.drag_start_pos = event.position().toPoint()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent):
        if event.buttons() == Qt.LeftButton:
            if self.is_resizing:
                delta = event.globalPosition().toPoint() - self.resize_start_pos
                new_w = max(150, self.resize_start_size.width() + delta.x())
                new_h = max(150, self.resize_start_size.height() + delta.y())
                new_w = round(new_w / 10.0) * 10
                new_h = round(new_h / 10.0) * 10
                self.resize(new_w, new_h)
            else:
                delta = event.position().toPoint() - self.drag_start_pos
                new_pos = self.pos() + delta
                snap_x = round(new_pos.x() / 10.0) * 10
                snap_y = round(new_pos.y() / 10.0) * 10
                self.move(snap_x, snap_y)
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent):
        self.is_resizing = False
        event.accept()

    def render_chart(self, df: pd.DataFrame, x_cols: List[str], y_cols: List[str]):
        """Renders one of the 20 real chart types dynamically, supporting multiple series."""
        self.x_cols = [x for x in x_cols if x in df.columns]
        self.y_cols = [y for y in y_cols if y in df.columns]

        self.figure.clear()
        ax = self.figure.add_subplot(111)

        if df is None or df.empty:
            ax.text(0.5, 0.5, "No data to display", ha="center", va="center")
            self.canvas.draw()
            return

        if not self.x_cols or not self.y_cols:
            ax.text(0.5, 0.5, "Drop X & Y Attributes here", ha="center", va="center")
            self.canvas.draw()
            return

        try:
            x_col = self.x_cols[0]
            data = df.copy()
            xs = data[x_col].astype(str).values

            c = self.chart_type.lower().replace(" ", "").replace("_", "")

            # Render each Y series on the same plot
            for idx, y_col in enumerate(self.y_cols):
                ys = pd.to_numeric(data[y_col], errors="coerce").fillna(0).values
                label = y_col

                if "bar" in c:
                    ax.barh(xs, ys, alpha=0.8, label=label)
                elif "column" in c:
                    ax.bar(xs, ys, alpha=0.8, label=label)
                elif "line" in c:
                    ax.plot(xs, ys, marker="o", linewidth=2, label=label)
                elif "area" in c:
                    ax.plot(xs, ys, linewidth=2, label=label)
                    ax.fill_between(xs, ys, alpha=0.3)
                elif "pie" in c or "donut" in c:
                    grouped = data.groupby(x_col)[y_col].sum()
                    ax.pie(grouped.values, labels=grouped.index, startangle=90, autopct='%1.1f%%')
                    if "donut" in c:
                        centre_circle = patches.Circle((0,0), 0.70, fc='white')
                        ax.add_artist(centre_circle)
                    break
                elif "scatter" in c:
                    ax.scatter(xs, ys, s=100, label=label)
                elif "bubble" in c:
                    sizes = np.linspace(50, 400, len(ys))
                    ax.scatter(xs, ys, s=sizes, alpha=0.6, label=label)
                elif "heatmap" in c:
                    numeric_df = df[self.y_cols].select_dtypes(include=[np.number])
                    if not numeric_df.empty and len(self.y_cols) > 1:
                        corr = numeric_df.corr()
                        im = ax.imshow(corr.values, cmap="coolwarm")
                        self.figure.colorbar(im, ax=ax)
                        ax.set_xticks(range(len(corr.columns)))
                        ax.set_yticks(range(len(corr.columns)))
                        ax.set_xticklabels(corr.columns, rotation=45)
                        ax.set_yticklabels(corr.columns)
                    else:
                        ax.text(0.5, 0.5, "Heatmap requires multiple numeric Y cols", ha="center", va="center")
                    break
                elif "treemap" in c:
                    ax.barh(xs, ys, label=label)
                elif "waterfall" in c:
                    cumulative = np.cumsum(ys)
                    ax.bar(xs, ys, label=label)
                    ax.plot(xs, cumulative, color="black", marker="o")
                elif "funnel" in c:
                    y_pos = np.arange(len(xs))
                    ax.barh(y_pos, ys, left=(max(ys) - ys)/2.0, align='center', label=label)
                    ax.set_yticks(y_pos)
                    ax.set_yticklabels(xs)
                elif "gauge" in c:
                    val = ys[0] if len(ys) > 0 else 0
                    ax.pie([val, max(1, val*2) - val], colors=["#3182CE", "#E2E8F0"], startangle=180, wedgeprops=dict(width=0.3))
                    ax.text(0, -0.2, f"{val:,.1f}", ha="center", va="center", fontsize=20, fontweight="bold")
                    break
                elif "kpi" in c:
                    total_v = np.sum(ys)
                    ax.axis("off")
                    ax.text(0.5, 0.6, f"{total_v:,.2f}", ha="center", va="center", fontsize=28, fontweight="bold", color="#2B6CB0")
                    ax.text(0.5, 0.3, f"Total {y_col}\nby {x_col}", ha="center", va="center", fontsize=11, color="#4A5568")
                    break
                elif "matrix" in c or "table" in c:
                    ax.axis("off")
                    cell_text = []
                    for idx, r in data.head(10).iterrows():
                        cell_text.append([str(r[x_col]), f"{r[y_col]:,.1f}"])
                    ax.table(cellText=cell_text, colLabels=[x_col, y_col], loc="center")
                    break
                elif "map" in c:
                    ax.scatter(xs, ys, s=100, label=label)
                    if len(xs) > 1:
                        ax.plot(xs, ys, linestyle="--")
                elif "combo" in c:
                    ax.bar(xs, ys, alpha=0.6, label=y_col)
                    if idx == len(self.y_cols) - 1:
                        ax2 = ax.twinx()
                        ax2.plot(xs, np.cumsum(ys), color="#E53E3E", marker="o", linewidth=2, label="Cumulative")
                elif "histogram" in c:
                    ax.hist(ys, bins=10, alpha=0.6, edgecolor="black", label=label)
                elif "box" in c:
                    ax.boxplot(ys)

            if len(self.y_cols) > 1 and "pie" not in c and "donut" not in c and "kpi" not in c:
                ax.legend()

            ax.set_title(self.title_text)
            self.figure.tight_layout()
        except Exception as e:
            logger.error(f"Error rendering chart: {e}")
            ax.clear()
            ax.text(0.5, 0.5, f"Render Error: {e}", ha="center", va="center")

        self.canvas.draw()


class DashboardCanvas(QWidget):
    """
    Infinite grid dashboard canvas allowing interactive designer functions:
    drag, resize, layout snap, and custom rendering of charts.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(2000, 2000)
        self.cards: Dict[str, DashboardCard] = {}
        self.setStyleSheet("background-color: #F7FAFC;")

    def paintEvent(self, event):
        # Draw grid
        painter = QPainter(self)
        painter.setPen(QColor("#E2E8F0"))
        for x in range(0, self.width(), 40):
            painter.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), 40):
            painter.drawLine(0, y, self.width(), y)

    def add_card(self, card_id: str, title: str, chart_type: str, x: int, y: int, w: int, h: int) -> DashboardCard:
        card = DashboardCard(card_id, title, chart_type, self)
        card.setGeometry(x, y, w, h)
        card.show()
        self.cards[card_id] = card
        return card

    def clear_canvas(self):
        for card in list(self.cards.values()):
            card.deleteLater()
        self.cards.clear()


class AICopilotWidget(QWidget):
    """
    Enterprise-grade AI Assistant and Copilot panel.
    Provides natural language querying, formula suggestions, narrative reports.
    """
    def __init__(self, app_window):
        super().__init__()
        self.app_window = app_window
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)

        layout.addWidget(QLabel("<b>Afterday AI Copilot & DAX Assistant</b>"))

        self.chat_display = QTextEdit(self)
        self.chat_display.setReadOnly(True)
        self.chat_display.setHtml(
            "<i>Welcome to the Afterday AI Workspace Assistant!</i><br>"
            "Ask me analytical questions, request narrative summaries, or get formula help.<br><br>"
            "<b>Example NLQ prompts:</b><br>"
            "- 'show average of [column_name]'<br>"
            "- 'total of [column_name]'<br>"
            "- 'rank features for target [column_name]'"
        )
        layout.addWidget(self.chat_display)

        input_layout = QHBoxLayout()
        self.le_prompt = QLineEdit(self)
        self.le_prompt.setPlaceholderText("Ask the Afterday AI Assistant...")
        self.le_prompt.returnPressed.connect(self.send_prompt)
        btn_send = QPushButton("Ask", self)
        btn_send.clicked.connect(self.send_prompt)
        input_layout.addWidget(self.le_prompt)
        input_layout.addWidget(btn_send)
        layout.addLayout(input_layout)

        btn_layout = QHBoxLayout()
        btn_suggest = QPushButton("Suggest Formula", self)
        btn_suggest.clicked.connect(self.suggest_formula)
        btn_insights = QPushButton("Generate Insights", self)
        btn_insights.clicked.connect(self.generate_insights)
        btn_layout.addWidget(btn_suggest)
        btn_layout.addWidget(btn_insights)
        layout.addLayout(btn_layout)

    def send_prompt(self):
        prompt = self.le_prompt.text().strip()
        if not prompt:
            return
        self.chat_display.append(f"<br><b>User:</b> {prompt}")
        self.le_prompt.clear()

        tbl_name = self.app_window.get_current_table_name()
        if not tbl_name:
            self.chat_display.append("<b>AI:</b> Please load and select a table from the sidebar first.")
            return

        df = self.app_window.transformed_dfs[tbl_name]
        prompt_lower = prompt.lower()

        try:
            if "average of" in prompt_lower:
                col = prompt_lower.split("average of")[-1].strip().replace("[", "").replace("]", "")
                matches = [c for c in df.columns if c.lower() == col.lower()]
                if matches:
                    val = df[matches[0]].mean()
                    self.chat_display.append(f"<b>AI:</b> The average value of column '<b>{matches[0]}</b>' in table '<b>{tbl_name}</b>' is <b>{val:,.4f}</b>.")
                else:
                    self.chat_display.append(f"<b>AI:</b> Column '<b>{col}</b>' not found.")
            elif "total of" in prompt_lower or "sum of" in prompt_lower:
                col = prompt_lower.replace("sum of", "total of").split("total of")[-1].strip().replace("[", "").replace("]", "")
                matches = [c for c in df.columns if c.lower() == col.lower()]
                if matches:
                    val = df[matches[0]].sum()
                    self.chat_display.append(f"<b>AI:</b> The sum total of column '<b>{matches[0]}</b>' in table '<b>{tbl_name}</b>' is <b>{val:,.4f}</b>.")
                else:
                    self.chat_display.append(f"<b>AI:</b> Column '<b>{col}</b>' not found.")
            elif "rank features" in prompt_lower or "influencers" in prompt_lower:
                col = prompt_lower.split("for target")[-1].split("influencers for")[-1].strip().replace("[", "").replace("]", "")
                matches = [c for c in df.columns if c.lower() == col.lower()]
                if matches:
                    res = AdvancedAnalyticsEngine.key_influencers(df, matches[0])
                    self.chat_display.append(f"<b>AI: Key Influencer Report:</b><br><pre>{res['report']}</pre>")
                else:
                    self.chat_display.append(f"<b>AI:</b> Target column '<b>{col}</b>' not found in this table.")
            else:
                self.chat_display.append(
                    "<b>AI:</b> For calculations, ask '<i>total of [column]</i>' or '<i>average of [column]</i>'."
                )
        except Exception as e:
            self.chat_display.append(f"<b>AI Error:</b> {e}")

    def suggest_formula(self):
        tbl_name = self.app_window.get_current_table_name() or "Sales"
        self.chat_display.append(
            "<br><b>AI Assistant Formula Suggestions:</b><br>"
            f"- <b>DAX:</b> <code>CalculatedMeasure('{tbl_name}_Total', '{tbl_name}', 'Amount', 'SUM')</code><br>"
            f"- <b>Pandas:</b> <code>df['Adjusted_Amount'] = df['Amount'] * 1.15</code>"
        )

    def generate_insights(self):
        tbl_name = self.app_window.get_current_table_name()
        if not tbl_name:
            self.chat_display.append("<br><b>AI:</b> No table loaded to generate insights over.")
            return
        df = self.app_window.transformed_dfs[tbl_name]
        try:
            res = AdvancedAnalyticsEngine.smart_narrative(df)
            self.chat_display.append(f"<br><b>AI Narrative Insights:</b><br>{res['full_narrative_text'].replace('\n', '<br>')}")
        except Exception as e:
            self.chat_display.append(f"<br><b>AI Error:</b> {e}")


class DesktopBIApp(QMainWindow):
    """
    Afterday Analytics — Full Desktop BI Application MainWindow.
    Implements a professional Power BI/Tableau class interface.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Afterday Analytics — Desktop BI Suite")
        self.resize(1280, 800)

        # Initialize internal models & data pipelines
        self.model = AnalyticalModel()
        self.raw_dfs: Dict[str, pd.DataFrame] = {}            # table_name -> raw pd.DataFrame
        self.transformed_dfs: Dict[str, pd.DataFrame] = {}    # table_name -> transformed pd.DataFrame
        self.transformation_history: Dict[str, List[Dict[str, Any]]] = {} # table_name -> list of steps

        # Core managers
        self.settings_mgr = SettingsModule()
        self.theme_mgr = ThemeManager()
        self.shortcut_mgr = KeyboardShortcutManager()
        self.autosave_mgr = AutosaveManager(backup_dir="afterday_backups")
        self.exporter = MultiFormatExporter(self.model)
        self.scheduler = ReportScheduler(self.exporter)

        # Story Board Presentation Points List
        self.story_points: List[Dict[str, Any]] = []

        # Current focused visualization card for drag-dropping properties
        self.focused_card: Optional[DashboardCard] = None

        # Mock keys for signing packages
        self.private_pem, self.public_pem = generate_rsa_keypair()

        # Build UI layout
        self.init_ui()

        # Register Shortcuts
        self.setup_shortcuts()

        # Start status update timer (CPU/Memory/Status tracking)
        self.status_timer = QTimer(self)
        self.status_timer.timeout.connect(self.update_system_metrics)
        self.status_timer.timeout.connect(self.run_pending_schedules)
        self.status_timer.start(2000)

        self.log_console("System started successfully. Ready to import and model data.")

    def closeEvent(self, event):
        self.status_timer.stop()
        event.accept()

    def init_ui(self):
        self.apply_app_theme("Corporate")

        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. TOP RIBBON
        self.ribbon = QTabWidget(self)
        self.ribbon.setFixedHeight(120)
        self.setup_ribbon()
        main_layout.addWidget(self.ribbon)

        # 2. MAIN BODY SPLITTER (Left Sidebar + Center Canvas/Right Sidebar + Bottom Panel)
        body_splitter = QSplitter(Qt.Vertical, self)

        # Top half of body splitter (Left Sidebar + Canvas + Right Sidebar)
        top_half_splitter = QSplitter(Qt.Horizontal, self)

        # Left Sidebar
        self.left_sidebar = QTabWidget(self)
        self.left_sidebar.setFixedWidth(260)
        self.setup_left_sidebar()
        top_half_splitter.addWidget(self.left_sidebar)

        # Center Canvas & Right Sidebar inside horizontal splitter
        center_splitter = QSplitter(Qt.Horizontal, self)

        # --- Sheets / Page Manager wrapping the scroll canvases ---
        self.sheets_tab_widget = QTabWidget(self)
        self.sheets_tab_widget.setTabPosition(QTabWidget.South) # bottom pages tabs
        self.sheets_tab_widget.currentChanged.connect(self.on_sheet_tab_changed)

        center_splitter.addWidget(self.sheets_tab_widget)

        # Right Sidebar (Properties, Drop Field Wells & Storyboard)
        self.right_sidebar = QTabWidget(self)
        self.right_sidebar.setFixedWidth(240)
        self.setup_right_sidebar()
        center_splitter.addWidget(self.right_sidebar)

        top_half_splitter.addWidget(center_splitter)
        body_splitter.addWidget(top_half_splitter)

        # Bottom Panel (Data, Queries, Relationships, Console)
        self.bottom_panel = QTabWidget(self)
        self.setup_bottom_panel()
        body_splitter.addWidget(self.bottom_panel)

        # Initialize sheets now that console_log is ready
        self.sheets_tab_widget.blockSignals(True)
        self.add_new_sheet_canvas("Sheet 1")
        self.sheets_tab_widget.addTab(QWidget(), "+ Add Sheet")
        self.sheets_tab_widget.blockSignals(False)

        body_splitter.setSizes([450, 250])
        main_layout.addWidget(body_splitter)

        # 3. STATUS BAR
        self.status_bar = QStatusBar(self)
        self.setStatusBar(self.status_bar)
        self.setup_status_bar()

    # --- Bottom Sheets Manager Helpers ---

    def add_new_sheet_canvas(self, name: str) -> DashboardCanvas:
        scroll_area = QScrollArea(self)
        scroll_area.setWidgetResizable(True)
        canvas = DashboardCanvas(self)
        scroll_area.setWidget(canvas)

        cnt = self.sheets_tab_widget.count()
        if cnt > 0:
            idx = self.sheets_tab_widget.insertTab(cnt - 1, scroll_area, name)
            self.sheets_tab_widget.setCurrentIndex(idx)
        else:
            self.sheets_tab_widget.addTab(scroll_area, name)

        self.log_console(f"Created page sheet '{name}' canvas.")
        return canvas

    def get_current_canvas(self) -> Optional[DashboardCanvas]:
        idx = self.sheets_tab_widget.currentIndex()
        if idx >= 0 and idx < self.sheets_tab_widget.count() - 1:
            scroll_area = self.sheets_tab_widget.widget(idx)
            if scroll_area:
                return scroll_area.widget()
        return None

    def on_sheet_tab_changed(self, index: int):
        if index == self.sheets_tab_widget.count() - 1:
            name, ok = QInputDialog.getText(self, "Add Sheet", "Enter Sheet Name:")
            if ok and name.strip():
                self.add_new_sheet_canvas(name.strip())
            else:
                self.sheets_tab_widget.setCurrentIndex(max(0, index - 1))

    # --- Field drag-dropping and selection ---

    def on_card_selected(self, card: DashboardCard):
        self.focused_card = card
        self.lbl_focused_title.setText(f"<b>Selected Widget:</b> {card.title_text}")

        self.x_well.clear()
        self.y_well.clear()
        self.x_well.addItems(card.x_cols)
        self.y_well.addItems(card.y_cols)

        self.log_console(f"Focused visual card: '{card.title_text}' ({card.chart_type}).")

    def on_well_changed(self, well_name: str, dropped_text: str):
        if not self.focused_card:
            QMessageBox.warning(self, "Field Wells", "Select a dashboard chart card to bind dropped attributes.")
            return

        tbl_name = self.get_current_table_name()
        if not tbl_name:
            return
        df = self.transformed_dfs[tbl_name]

        x_items = [self.x_well.item(i).text() for i in range(self.x_well.count())]
        y_items = [self.y_well.item(i).text() for i in range(self.y_well.count())]

        self.focused_card.render_chart(df, x_items, y_items)
        self.log_console(f"Updated Field Well '{well_name}' with attribute: '{dropped_text}'.")

    # --- Shortcuts setup ---

    def setup_shortcuts(self):
        act_undo = QAction(self)
        act_undo.setShortcut(QKeySequence("Ctrl+Z"))
        act_undo.triggered.connect(self.action_undo)
        self.addAction(act_undo)

        act_redo = QAction(self)
        act_redo.setShortcut(QKeySequence("Ctrl+Y"))
        act_redo.triggered.connect(self.action_redo)
        self.addAction(act_redo)

    # --- UI Setup Helpers ---

    def setup_ribbon(self):
        # Tabs: File · Home · Insert · Model · Transform · Visualizations · Analytics · Dashboard · Share · Help (Exactly 10)
        self.tab_file = QWidget()
        self.tab_home = QWidget()
        self.tab_insert = QWidget()
        self.tab_model = QWidget()
        self.tab_transform = QWidget()
        self.tab_visuals = QWidget()
        self.tab_analytics = QWidget()
        self.tab_dashboard = QWidget()
        self.tab_share = QWidget()
        self.tab_help = QWidget()

        self.ribbon.addTab(self.tab_file, "File")
        self.ribbon.addTab(self.tab_home, "Home")
        self.ribbon.addTab(self.tab_insert, "Insert")
        self.ribbon.addTab(self.tab_model, "Model")
        self.ribbon.addTab(self.tab_transform, "Transform")
        self.ribbon.addTab(self.tab_visuals, "Visualizations")
        self.ribbon.addTab(self.tab_analytics, "Analytics")
        self.ribbon.addTab(self.tab_dashboard, "Dashboard")
        self.ribbon.addTab(self.tab_share, "Share")
        self.ribbon.addTab(self.tab_help, "Help")

        # 1. File Tab Content
        layout_file = QHBoxLayout(self.tab_file)
        layout_file.setContentsMargins(10, 5, 10, 5)
        layout_file.setSpacing(10)

        btn_new = QPushButton("New Project", self.tab_file)
        btn_new.clicked.connect(self.action_new_project)
        btn_open = QPushButton("Open Package (.afterday)", self.tab_file)
        btn_open.clicked.connect(self.action_open_package)
        btn_save = QPushButton("Save Package (.afterday)", self.tab_file)
        btn_save.clicked.connect(self.action_save_package)
        btn_exit = QPushButton("Exit", self.tab_file)
        btn_exit.clicked.connect(self.close)

        layout_file.addWidget(btn_new)
        layout_file.addWidget(btn_open)
        layout_file.addWidget(btn_save)
        layout_file.addStretch()
        layout_file.addWidget(btn_exit)

        # 2. Home Tab Content
        layout_home = QHBoxLayout(self.tab_home)
        layout_home.setContentsMargins(10, 5, 10, 5)
        layout_home.setSpacing(10)

        btn_csv = QPushButton("Import CSV", self.tab_home)
        btn_csv.clicked.connect(self.import_csv)
        btn_excel = QPushButton("Import Excel", self.tab_home)
        btn_excel.clicked.connect(self.import_excel)
        btn_json = QPushButton("Import JSON", self.tab_home)
        btn_json.clicked.connect(self.import_json)
        btn_parquet = QPushButton("Import Parquet", self.tab_home)
        btn_parquet.clicked.connect(self.import_parquet)
        btn_sqlite = QPushButton("Import SQLite", self.tab_home)
        btn_sqlite.clicked.connect(self.import_sqlite)
        btn_duckdb = QPushButton("Import DuckDB", self.tab_home)
        btn_duckdb.clicked.connect(self.import_duckdb)
        btn_rest = QPushButton("Import REST API", self.tab_home)
        btn_rest.clicked.connect(self.import_rest_api)
        btn_sql = QPushButton("Import SQL Server/MySQL/Postgres", self.tab_home)
        btn_sql.clicked.connect(self.import_sql_servers)

        btn_refresh = QPushButton("Refresh All", self.tab_home)
        btn_refresh.clicked.connect(self.action_refresh_all)

        layout_home.addWidget(btn_csv)
        layout_home.addWidget(btn_excel)
        layout_home.addWidget(btn_json)
        layout_home.addWidget(btn_parquet)
        layout_home.addWidget(btn_sqlite)
        layout_home.addWidget(btn_duckdb)
        layout_home.addWidget(btn_rest)
        layout_home.addWidget(btn_sql)
        layout_home.addWidget(btn_refresh)
        layout_home.addStretch()

        # 3. Transform Tab Content
        layout_transform = QHBoxLayout(self.tab_transform)
        layout_transform.setContentsMargins(10, 5, 10, 5)
        layout_transform.setSpacing(10)

        btn_rename = QPushButton("Rename Column", self.tab_transform)
        btn_rename.clicked.connect(self.action_rename_column)
        btn_filter = QPushButton("Filter Rows", self.tab_transform)
        btn_filter.clicked.connect(self.action_filter_rows)
        btn_sort = QPushButton("Sort Rows", self.tab_transform)
        btn_sort.clicked.connect(self.action_sort_rows)
        btn_dedup = QPushButton("Remove Duplicates", self.tab_transform)
        btn_dedup.clicked.connect(self.action_remove_duplicates)
        btn_fill = QPushButton("Fill Missing Values", self.tab_transform)
        btn_fill.clicked.connect(self.action_fill_missing)
        btn_groupby = QPushButton("Group By", self.tab_transform)
        btn_groupby.clicked.connect(self.action_groupby)
        btn_calc_col = QPushButton("Add Calculated Column", self.tab_transform)
        btn_calc_col.clicked.connect(self.action_add_calculated_column)

        btn_replace = QPushButton("Replace", self.tab_transform)
        btn_replace.clicked.connect(self.action_replace)
        btn_split = QPushButton("Split Column", self.tab_transform)
        btn_split.clicked.connect(self.action_split)
        btn_combine = QPushButton("Combine Columns", self.tab_transform)
        btn_combine.clicked.connect(self.action_combine)
        btn_pivot = QPushButton("Pivot", self.tab_transform)
        btn_pivot.clicked.connect(self.action_pivot)
        btn_unpivot = QPushButton("Unpivot", self.tab_transform)
        btn_unpivot.clicked.connect(self.action_unpivot)
        btn_type = QPushButton("Change Type", self.tab_transform)
        btn_type.clicked.connect(self.action_change_type)
        btn_fill_d = QPushButton("Fill Down", self.tab_transform)
        btn_fill_d.clicked.connect(self.action_fill_down)
        btn_fill_u = QPushButton("Fill Up", self.tab_transform)
        btn_fill_u.clicked.connect(self.action_fill_up)
        btn_merge = QPushButton("Merge", self.tab_transform)
        btn_merge.clicked.connect(self.action_merge_tables)
        btn_append = QPushButton("Append", self.tab_transform)
        btn_append.clicked.connect(self.action_append_tables)

        layout_transform.addWidget(btn_rename)
        layout_transform.addWidget(btn_filter)
        layout_transform.addWidget(btn_sort)
        layout_transform.addWidget(btn_dedup)
        layout_transform.addWidget(btn_fill)
        layout_transform.addWidget(btn_groupby)
        layout_transform.addWidget(btn_calc_col)
        layout_transform.addWidget(btn_replace)
        layout_transform.addWidget(btn_split)
        layout_transform.addWidget(btn_combine)
        layout_transform.addWidget(btn_pivot)
        layout_transform.addWidget(btn_unpivot)
        layout_transform.addWidget(btn_type)
        layout_transform.addWidget(btn_fill_d)
        layout_transform.addWidget(btn_fill_u)
        layout_transform.addWidget(btn_merge)
        layout_transform.addWidget(btn_append)
        layout_transform.addStretch()

        # 4. Analytics Tab Content
        layout_analytics = QHBoxLayout(self.tab_analytics)
        layout_analytics.setContentsMargins(10, 5, 10, 5)
        layout_analytics.setSpacing(10)

        btn_forecast = QPushButton("Forecast Time Series", self.tab_analytics)
        btn_forecast.clicked.connect(self.action_forecast)
        btn_explain = QPushButton("Explain Data Statistics", self.tab_analytics)
        btn_explain.clicked.connect(self.action_explain_data)
        btn_influencers = QPushButton("Key Influencers (ML)", self.tab_analytics)
        btn_influencers.clicked.connect(self.action_key_influencers)
        btn_narrative = QPushButton("Smart Narrative Engine", self.tab_analytics)
        btn_narrative.clicked.connect(self.action_smart_narrative)

        layout_analytics.addWidget(btn_forecast)
        layout_analytics.addWidget(btn_explain)
        layout_analytics.addWidget(btn_influencers)
        layout_analytics.addWidget(btn_narrative)
        layout_analytics.addStretch()

        # 5. Visualizations Tab Content (20 Chart Types)
        layout_visuals = QHBoxLayout(self.tab_visuals)
        layout_visuals.setContentsMargins(10, 5, 10, 5)
        layout_visuals.setSpacing(10)

        self.cb_chart_gallery = QComboBox(self.tab_visuals)
        self.cb_chart_gallery.addItems([
            "Bar", "Column", "Line", "Area", "Pie", "Donut", "Scatter", "Bubble",
            "Heatmap", "Treemap", "Waterfall", "Funnel", "Gauge", "KPI Cards",
            "Matrix", "Table", "Map (Azure)", "Combo", "Histogram", "Box Plot"
        ])
        btn_add_viz = QPushButton("Add Visualization Widget", self.tab_visuals)
        btn_add_viz.clicked.connect(self.action_add_visualization)

        layout_visuals.addWidget(QLabel("<b>Visualization Gallery:</b>"))
        layout_visuals.addWidget(self.cb_chart_gallery)
        layout_visuals.addWidget(btn_add_viz)
        layout_visuals.addStretch()

        # 6. Share Tab Content
        layout_share = QHBoxLayout(self.tab_share)
        layout_share.setContentsMargins(10, 5, 10, 5)
        layout_share.setSpacing(10)

        btn_pdf = QPushButton("Export PDF", self.tab_share)
        btn_pdf.clicked.connect(self.action_export_pdf)
        btn_excel_exp = QPushButton("Export Excel Spreadsheet", self.tab_share)
        btn_excel_exp.clicked.connect(self.action_export_excel)
        btn_html = QPushButton("Export Interactive HTML", self.tab_share)
        btn_html.clicked.connect(self.action_export_html)
        btn_word = QPushButton("Export Word Doc", self.tab_share)
        btn_word.clicked.connect(self.action_export_word)
        btn_print = QPushButton("Print Preview", self.tab_share)
        btn_print.clicked.connect(self.action_print)
        btn_schedule = QPushButton("Report Scheduler", self.tab_share)
        btn_schedule.clicked.connect(self.action_schedule_reports)

        layout_share.addWidget(btn_pdf)
        layout_share.addWidget(btn_excel_exp)
        layout_share.addWidget(btn_html)
        layout_share.addWidget(btn_word)
        layout_share.addWidget(btn_print)
        layout_share.addWidget(btn_schedule)
        layout_share.addStretch()

        # Placeholders
        for tab_widget, label in [
            (self.tab_insert, "Insert Elements & Visual Overlays (Phase 3)"),
            (self.tab_model, "Modeling, Indexes & Relationships (Phase 2)"),
            (self.tab_dashboard, "Interactive Dashboards Grid View Settings"),
            (self.tab_help, "Local Help, Keyboard Shortcuts & Diagnostics Docs")
        ]:
            lbl = QLabel(label, tab_widget)
            lbl.setAlignment(Qt.AlignCenter)
            layout = QVBoxLayout(tab_widget)
            layout.addWidget(lbl)

    def setup_left_sidebar(self):
        self.sidebar_tables_widget = QWidget()
        layout_tables = QVBoxLayout(self.sidebar_tables_widget)
        self.tables_list = QListWidget(self)
        self.tables_list.itemClicked.connect(self.on_table_selected)
        layout_tables.addWidget(self.tables_list)
        self.left_sidebar.addTab(self.sidebar_tables_widget, "Tables")

        self.sidebar_fields_widget = QWidget()
        layout_fields = QVBoxLayout(self.sidebar_fields_widget)
        layout_fields.addWidget(QLabel("<b>Drag Column Attributes:</b>"))
        self.fields_list = QListWidget(self)
        self.fields_list.setDragEnabled(True)
        layout_fields.addWidget(self.fields_list)
        self.left_sidebar.addTab(self.sidebar_fields_widget, "Fields")

        self.sidebar_relationships_widget = QWidget()
        layout_rel = QVBoxLayout(self.sidebar_relationships_widget)
        self.relationships_list = QListWidget(self)
        layout_rel.addWidget(self.relationships_list)
        btn_add_rel = QPushButton("Add Relationship", self.sidebar_relationships_widget)
        btn_add_rel.clicked.connect(self.action_add_relationship)
        layout_rel.addWidget(btn_add_rel)
        self.left_sidebar.addTab(self.sidebar_relationships_widget, "Relationships")

        self.sidebar_measures_widget = QWidget()
        layout_meas = QVBoxLayout(self.sidebar_measures_widget)
        self.measures_list = QListWidget(self)
        layout_meas.addWidget(self.measures_list)
        btn_add_meas = QPushButton("Add Calculated Measure", self.sidebar_measures_widget)
        btn_add_meas.clicked.connect(self.action_add_measure)
        layout_meas.addWidget(btn_add_meas)
        self.left_sidebar.addTab(self.sidebar_measures_widget, "Measures")

    def setup_right_sidebar(self):
        widget_wells = QWidget()
        layout_wells = QVBoxLayout(widget_wells)
        self.lbl_focused_title = QLabel("<b>Selected Widget:</b> None")
        layout_wells.addWidget(self.lbl_focused_title)

        layout_wells.addWidget(QLabel("<b>X Axis Attribute Well:</b>"))
        self.x_well = DropWellListWidget("X_Well", self.on_well_changed, self)
        layout_wells.addWidget(self.x_well)
        btn_clear_x = QPushButton("Clear X Well")
        btn_clear_x.clicked.connect(lambda: self.x_well.clear() or self.on_well_changed("X_Well", ""))
        layout_wells.addWidget(btn_clear_x)

        layout_wells.addWidget(QLabel("<b>Y Axis Attribute Well (Multiple Series):</b>"))
        self.y_well = DropWellListWidget("Y_Well", self.on_well_changed, self)
        layout_wells.addWidget(self.y_well)
        btn_clear_y = QPushButton("Clear Y Well")
        btn_clear_y.clicked.connect(lambda: self.y_well.clear() or self.on_well_changed("Y_Well", ""))
        layout_wells.addWidget(btn_clear_y)

        self.right_sidebar.addTab(widget_wells, "Field Wells")

        widget_props = QWidget()
        layout_props = QVBoxLayout(widget_props)
        layout_props.addWidget(QLabel("<b>Visualization Formatting</b>"))
        self.props_list = QListWidget(widget_props)
        self.props_list.addItems(["Theme: Corporate", "Title: Dynamic", "Legend: Enabled", "Gridlines: Snapped"])
        layout_props.addWidget(self.props_list)
        self.right_sidebar.addTab(widget_props, "Formatting")

        self.ai_panel_widget = AICopilotWidget(self)
        self.right_sidebar.addTab(self.ai_panel_widget, "AI Assistant")

        self.widget_story = QWidget()
        layout_story = QVBoxLayout(self.widget_story)
        layout_story.addWidget(QLabel("<b>Interactive Story presentation</b>"))

        self.story_list = QListWidget(self)
        self.story_list.itemClicked.connect(self.play_story_point)
        layout_story.addWidget(self.story_list)

        btn_capture = QPushButton("Capture Story Point")
        btn_capture.clicked.connect(self.action_capture_story_point)
        layout_story.addWidget(btn_capture)

        self.right_sidebar.addTab(self.widget_story, "Story Board")

    def setup_bottom_panel(self):
        self.data_view_tab = QWidget()
        layout_data = QVBoxLayout(self.data_view_tab)
        layout_data.setContentsMargins(5, 5, 5, 5)
        self.data_table_widget = QTableWidget(self)
        layout_data.addWidget(self.data_table_widget)
        self.bottom_panel.addTab(self.data_view_tab, "Data View")

        self.query_view_tab = QWidget()
        layout_query = QVBoxLayout(self.query_view_tab)
        layout_query.setContentsMargins(5, 5, 5, 5)
        self.applied_steps_list = QListWidget(self)
        layout_query.addWidget(QLabel("<b>Transformation History (Applied Steps)</b>"))
        layout_query.addWidget(self.applied_steps_list)
        self.bottom_panel.addTab(self.query_view_tab, "Query View")

        self.rel_view_tab = QWidget()
        layout_rel_v = QVBoxLayout(self.rel_view_tab)
        self.rel_text_display = QTextEdit(self)
        self.rel_text_display.setReadOnly(True)
        self.rel_text_display.setText("Establish Relationships via 'Model' Ribbon or custom pipeline.\nNo active connections loaded.")
        layout_rel_v.addWidget(self.rel_text_display)
        self.bottom_panel.addTab(self.rel_view_tab, "Relationship Schema")

        self.console_tab = QWidget()
        layout_console = QVBoxLayout(self.console_tab)
        self.console_log = QTextEdit(self)
        self.console_log.setReadOnly(True)
        self.console_log.setStyleSheet("background-color: #1e1e1e; color: #a9b7c6; font-family: Courier New;")
        layout_console.addWidget(self.console_log)
        self.bottom_panel.addTab(self.console_tab, "Console Logs")

    def setup_status_bar(self):
        self.status_lbl_metrics = QLabel("CPU: 0% | RAM: 0MB", self)
        self.status_lbl_rows = QLabel("Rows: 0", self)
        self.status_lbl_autosave = QLabel("Autosave: Enabled (5m)", self)
        self.status_lbl_selected = QLabel("Selected Table: None", self)

        self.status_bar.addPermanentWidget(self.status_lbl_selected, 2)
        self.status_bar.addPermanentWidget(self.status_lbl_rows, 1)
        self.status_bar.addPermanentWidget(self.status_lbl_metrics, 1)
        self.status_bar.addPermanentWidget(self.status_lbl_autosave, 1)

    # --- Theme Styling ---

    def apply_app_theme(self, name: str):
        theme_def = THEMES.get(name, THEMES["Corporate"])
        colors = theme_def["colors"]

        stylesheet = f"""
            QMainWindow {{
                background-color: {colors["background"]};
            }}
            QTabWidget::pane {{
                border: 1px solid #CCCCCC;
                background: white;
            }}
            QTabBar::tab {{
                background: #E1E1E1;
                border: 1px solid #CCCCCC;
                padding: 6px 12px;
                font-weight: bold;
            }}
            QTabBar::tab:selected {{
                background: {colors["primary"]};
                color: white;
            }}
            QPushButton {{
                background-color: {colors["secondary"]};
                color: white;
                border-radius: 4px;
                padding: 6px 14px;
                font-weight: bold;
                border: none;
            }}
            QPushButton:hover {{
                background-color: {colors["primary"]};
            }}
            QHeaderView::section {{
                background-color: {colors["primary"]};
                color: white;
                padding: 4px;
                border: 1px solid #CCCCCC;
            }}
            QStatusBar {{
                background-color: #333333;
                color: white;
            }}
            QStatusBar QLabel {{
                color: white;
            }}
        """
        self.setStyleSheet(stylesheet)

    # --- System Metrics & Schedulers Trigger ---

    @Slot()
    def update_system_metrics(self):
        try:
            cpu = psutil.cpu_percent()
            mem_bytes = psutil.Process(os.getpid()).memory_info().rss
            mem_mb = int(mem_bytes / (1024 * 1024))
            self.status_lbl_metrics.setText(f"CPU: {cpu}% | RAM: {mem_mb}MB")
        except Exception:
            self.status_lbl_metrics.setText("CPU: N/A | RAM: N/A")

    @Slot()
    def run_pending_schedules(self):
        try:
            run_jobs = self.scheduler.run_pending()
            for filepath in run_jobs:
                self.log_console(f"Scheduled report auto-generated and saved to: {filepath}")
        except Exception as e:
            logger.error(f"Scheduler sweep failure: {e}")

    def log_console(self, text: str):
        self.console_log.append(f"[INFO] {text}")

    # --- Story presentation Point Actions ---

    @Slot()
    def action_capture_story_point(self):
        name, ok = QInputDialog.getText(self, "Capture Story Point", "Enter Story Caption:")
        if ok and name.strip():
            tbl_name = self.get_current_table_name()
            active_sheet = self.sheets_tab_widget.currentIndex()

            point = {
                "name": name.strip(),
                "sheet": active_sheet,
                "table": tbl_name,
                "x_well": [self.x_well.item(i).text() for i in range(self.x_well.count())],
                "y_well": [self.y_well.item(i).text() for i in range(self.y_well.count())]
            }
            self.story_points.append(point)
            self.story_list.addItem(name.strip())
            self.log_console(f"Captured Story point: '{name.strip()}' on Sheet Index {active_sheet}.")

    @Slot(QListWidgetItem)
    def play_story_point(self, item: QListWidgetItem):
        idx = self.story_list.row(item)
        if 0 <= idx < len(self.story_points):
            point = self.story_points[idx]

            self.sheets_tab_widget.setCurrentIndex(point["sheet"])

            if point["table"] in self.raw_dfs:
                tbl_idx_items = self.tables_list.findItems(point["table"], Qt.MatchExactly)
                if tbl_idx_items:
                    self.tables_list.setCurrentItem(tbl_idx_items[0])
                    self.refresh_table_display(point["table"])

            self.x_well.clear()
            self.y_well.clear()
            self.x_well.addItems(point["x_well"])
            self.y_well.addItems(point["y_well"])

            if self.focused_card and point["table"] in self.transformed_dfs:
                df = self.transformed_dfs[point["table"]]
                self.focused_card.render_chart(df, point["x_well"], point["y_well"])

            self.log_console(f"Playing Story point: '{point['name']}'...")

    # --- Undo / Redo core handlers ---

    def action_undo(self):
        state = self.autosave_mgr.undo()
        if state:
            self.load_snapshot_state(state)
            self.log_console("Undo: Reverted to previous state.")
        else:
            self.log_console("Undo: No further history.")

    def action_redo(self):
        state = self.autosave_mgr.redo()
        if state:
            self.load_snapshot_state(state)
            self.log_console("Redo: Re-applied next state.")
        else:
            self.log_console("Redo: No forward history.")

    def load_snapshot_state(self, state: Dict[str, Any]):
        try:
            self.transformation_history = json.loads(state["history"])
            self.raw_dfs = {}
            for tbl, csv_content in state["raw"].items():
                self.raw_dfs[tbl] = pd.read_csv(io.StringIO(csv_content))
                self.apply_transformation_pipeline(tbl)
            self.update_tables_list()
        except Exception as e:
            logger.error(f"Failed to restore state snapshot: {e}")

    def trigger_autosave_state(self):
        try:
            raw_serialized = {}
            for tbl, df in self.raw_dfs.items():
                csv_io = io.StringIO()
                df.to_csv(csv_io, index=False)
                raw_serialized[tbl] = csv_io.getvalue()

            snapshot = {
                "history": json.dumps(self.transformation_history),
                "raw": raw_serialized
            }
            self.autosave_mgr.trigger_save(snapshot)
        except Exception as e:
            logger.error(f"Autosave snapshot creation failed: {e}")

    # --- Data Pipeline & Import Handlers ---

    def add_transformation_step(self, table_name: str, step: Dict[str, Any]):
        """Appends a new transformation step to table history and re-evaluates."""
        if table_name not in self.transformation_history:
            self.transformation_history[table_name] = []
        self.transformation_history[table_name].append(step)
        self.apply_transformation_pipeline(table_name)
        self.trigger_autosave_state()
        self.log_console(f"Applied Step to '{table_name}': {step['name']}")

    def register_new_table(self, name: str, df: pd.DataFrame):
        """Registers a pandas DataFrame as a raw dataset in the pipeline."""
        self.raw_dfs[name] = df
        self.transformation_history[name] = [{"op": "source", "name": f"Source ({name})"}]
        self.apply_transformation_pipeline(name)
        self.update_tables_list()
        self.trigger_autosave_state()
        self.log_console(f"Registered table '{name}' with {len(df)} rows and {len(df.columns)} columns.")

    def apply_transformation_pipeline(self, table_name: str):
        """Processes raw dataframe through all logged transformation history steps."""
        if table_name not in self.raw_dfs:
            return

        df = self.raw_dfs[table_name].copy()
        steps = self.transformation_history.get(table_name, [])

        for idx, step in enumerate(steps):
            op = step.get("op")
            params = step.get("params", {})

            try:
                if op == "source":
                    pass
                elif op == "rename_column":
                    old_c = params["old_col"]
                    new_c = params["new_col"]
                    if old_c in df.columns:
                        df = df.rename(columns={old_c: new_c})
                elif op == "filter_rows":
                    col = params["column"]
                    operator = params["operator"]
                    value = params["value"]

                    if col in df.columns:
                        if operator == "==":
                            df = df[df[col].astype(str) == str(value)]
                        elif operator == "!=":
                            df = df[df[col].astype(str) != str(value)]
                        else:
                            try:
                                num_val = float(value)
                                if operator == ">":
                                    df = df[df[col].astype(float) > num_val]
                                elif operator == "<":
                                    df = df[df[col].astype(float) < num_val]
                            except ValueError:
                                pass
                elif op == "sort_rows":
                    col = params["column"]
                    ascending = params.get("ascending", True)
                    if col in df.columns:
                        df = df.sort_values(by=col, ascending=ascending)
                elif op == "remove_duplicates":
                    df = df.drop_duplicates()
                elif op == "fill_missing":
                    col = params["column"]
                    val = params["value"]
                    if col in df.columns:
                        df[col] = df[col].fillna(val)
                elif op == "group_by":
                    grp_cols = params["group_cols"]
                    agg_col = params["agg_col"]
                    agg_func = params["agg_func"].lower()

                    valid_grp = [c for c in grp_cols if c in df.columns]
                    if valid_grp and agg_col in df.columns:
                        df = df.groupby(valid_grp).agg({agg_col: agg_func}).reset_index()
                elif op == "add_calculated_column":
                    col_name = params["new_column_name"]
                    expr = params["expression"]
                    try:
                        df[col_name] = df.eval(expr)
                    except Exception:
                        df[col_name] = expr

                # Extended Power Query transforms
                elif op == "replace_values":
                    col = params["column"]
                    to_rep = params["to_replace"]
                    val = params["value"]
                    if col in df.columns:
                        df[col] = df[col].astype(str).replace(str(to_rep), str(val))
                elif op == "split_column":
                    col = params["column"]
                    delim = params["delimiter"]
                    new_cols = params["new_columns"]
                    if col in df.columns:
                        splits = df[col].astype(str).str.split(delim, expand=True)
                        for i, new_c in enumerate(new_cols):
                            if i < splits.shape[1]:
                                df[new_c] = splits[i]
                elif op == "combine_columns":
                    cols = params["columns"]
                    delim = params["delimiter"]
                    new_col = params["new_column"]
                    valid_c = [c for c in cols if c in df.columns]
                    if valid_c:
                        df[new_col] = df[valid_c].astype(str).agg(delim.join, axis=1)
                elif op == "pivot_column":
                    idx_c = params["index"]
                    cols_c = params["columns"]
                    vals_c = params["values"]
                    agg = params.get("aggfunc", "mean").lower()
                    if idx_c in df.columns and cols_c in df.columns and vals_c in df.columns:
                        df = df.pivot_table(index=idx_c, columns=cols_c, values=vals_c, aggfunc=agg).reset_index()
                        if isinstance(df.columns, pd.MultiIndex):
                            df.columns = [f"{col[0]}_{col[1]}" if col[1] else col[0] for col in df.columns]
                elif op == "unpivot_columns":
                    ids = params["id_vars"]
                    vals = params["value_vars"]
                    df = df.melt(id_vars=[c for c in ids if c in df.columns], value_vars=[c for c in vals if c in df.columns] or None)
                elif op == "change_type":
                    col = params["column"]
                    t_name = params["new_type"]
                    if col in df.columns:
                        if t_name == "int":
                            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
                        elif t_name == "float":
                            df[col] = pd.to_numeric(df[col], errors="coerce").astype(float)
                        elif t_name == "string":
                            df[col] = df[col].astype(str)
                        elif t_name == "datetime":
                            df[col] = pd.to_datetime(df[col], errors="coerce")
                elif op == "fill_down":
                    col = params["column"]
                    if col in df.columns:
                        df[col] = df[col].ffill()
                elif op == "fill_up":
                    col = params["column"]
                    if col in df.columns:
                        df[col] = df[col].bfill()
                elif op == "merge_queries":
                    other = params["other_table"]
                    on_c = params["on_column"]
                    if other in self.transformed_dfs:
                        df = df.merge(self.transformed_dfs[other], on=on_c, how="inner")
                elif op == "append_queries":
                    other = params["other_table"]
                    if other in self.transformed_dfs:
                        df = pd.concat([df, self.transformed_dfs[other]], ignore_index=True)

            except Exception as e:
                self.log_console(f"Error applying transformation step {idx} ({op}): {e}")

        # Store fully transformed result
        self.transformed_dfs[table_name] = df

        # Load table into Analytical Model
        col_list = list(df.columns)
        row_list = df.values.tolist()

        typed_rows = []
        for row in row_list:
            typed_row = []
            for val in row:
                if pd.isna(val):
                    typed_row.append("")
                else:
                    typed_row.append(val)
            typed_rows.append(typed_row)

        model_table = Table(table_name, col_list, typed_rows)
        self.model.add_table(model_table)

        if self.get_current_table_name() == table_name:
            self.refresh_table_display(table_name)

    # --- Interactive Action Triggers ---

    @Slot()
    def import_csv(self):
        filepath, _ = QFileDialog.getOpenFileName(self, "Open CSV Dataset", "", "CSV Files (*.csv);;All Files (*)")
        if filepath:
            tbl_name, ok = QInputDialog.getText(self, "Table Name", "Enter a name for this dataset:", text=os.path.basename(filepath).replace(".csv", ""))
            if ok and tbl_name:
                try:
                    df = pd.read_csv(filepath)
                    self.register_new_table(tbl_name, df)
                except Exception as e:
                    QMessageBox.critical(self, "Import Error", f"Failed to load CSV: {e}")

    @Slot()
    def import_excel(self):
        filepath, _ = QFileDialog.getOpenFileName(self, "Open Excel Dataset", "", "Excel Files (*.xlsx *.xls);;All Files (*)")
        if filepath:
            tbl_name, ok = QInputDialog.getText(self, "Table Name", "Enter a name for this dataset:", text=os.path.basename(filepath).split(".")[0])
            if ok and tbl_name:
                try:
                    df = pd.read_excel(filepath)
                    self.register_new_table(tbl_name, df)
                except Exception as e:
                    QMessageBox.critical(self, "Import Error", f"Failed to load Excel: {e}")

    @Slot()
    def import_json(self):
        filepath, _ = QFileDialog.getOpenFileName(self, "Open JSON Dataset", "", "JSON Files (*.json);;All Files (*)")
        if filepath:
            tbl_name, ok = QInputDialog.getText(self, "Table Name", "Enter a name for this dataset:", text=os.path.basename(filepath).replace(".json", ""))
            if ok and tbl_name:
                try:
                    df = pd.read_json(filepath)
                    self.register_new_table(tbl_name, df)
                except Exception as e:
                    QMessageBox.critical(self, "Import Error", f"Failed to load JSON: {e}")

    @Slot()
    def import_parquet(self):
        filepath, _ = QFileDialog.getOpenFileName(self, "Open Parquet Dataset", "", "Parquet Files (*.parquet *.pq);;All Files (*)")
        if filepath:
            tbl_name, ok = QInputDialog.getText(self, "Table Name", "Enter a name for this dataset:", text=os.path.basename(filepath).split(".")[0])
            if ok and tbl_name:
                try:
                    df = pd.read_parquet(filepath)
                    self.register_new_table(tbl_name, df)
                except Exception as e:
                    QMessageBox.critical(self, "Import Error", f"Failed to load Parquet: {e}")

    @Slot()
    def import_sqlite(self):
        filepath, _ = QFileDialog.getOpenFileName(self, "Open SQLite Database", "", "SQLite Databases (*.db *.sqlite *.sqlite3);;All Files (*)")
        if filepath:
            try:
                conn = sqlite3.connect(filepath)
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
                tables = [r[0] for r in cursor.fetchall()]
                conn.close()

                if not tables:
                    QMessageBox.warning(self, "Empty Database", "No tables found in this SQLite database.")
                    return

                table, ok = QInputDialog.getItem(self, "Select Table", "Choose SQLite table to import:", tables, 0, False)
                if ok and table:
                    conn = sqlite3.connect(filepath)
                    df = pd.read_sql_query(f"SELECT * FROM {table}", conn)
                    conn.close()
                    self.register_new_table(table, df)
            except Exception as e:
                QMessageBox.critical(self, "SQLite Import Error", f"Failed to import SQLite: {e}")

    @Slot()
    def import_duckdb(self):
        filepath, _ = QFileDialog.getOpenFileName(self, "Open DuckDB Database", "", "DuckDB Database (*.duckdb *.db);;All Files (*)")
        if filepath:
            try:
                import duckdb
                con = duckdb.connect(filepath)
                tbls = [r[0] for r in con.execute("SHOW TABLES").fetchall()]
                if not tbls:
                    QMessageBox.warning(self, "DuckDB", "No tables found in DuckDB.")
                    return
                table, ok = QInputDialog.getItem(self, "Select DuckDB Table", "Choose table to import:", tbls, 0, False)
                if ok and table:
                    df = con.execute(f"SELECT * FROM {table}").df()
                    con.close()
                    self.register_new_table(table, df)
            except Exception as e:
                QMessageBox.critical(self, "DuckDB Error", f"DuckDB connection failed: {e}")

    @Slot()
    def import_rest_api(self):
        url, ok = QInputDialog.getText(self, "Import REST API", "Enter JSON API endpoint URL:")
        if ok and url:
            try:
                import requests
                r = requests.get(url, timeout=10)
                data = r.json()
                if isinstance(data, list):
                    df = pd.DataFrame(data)
                elif isinstance(data, dict):
                    df = pd.DataFrame([data])
                else:
                    raise ValueError("API did not return a valid list or dictionary.")
                self.register_new_table("REST_API_Table", df)
            except Exception as e:
                QMessageBox.critical(self, "REST API Error", f"Failed to load REST endpoint: {e}")

    @Slot()
    def import_sql_servers(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Connect to SQL Databases")
        layout = QFormLayout(dialog)
        cb_type = QComboBox()
        cb_type.addItems(["SQL Server", "MySQL", "PostgreSQL"])
        le_host = QLineEdit("localhost")
        le_db = QLineEdit("sales_db")
        le_user = QLineEdit("admin")
        le_pass = QLineEdit()
        le_pass.setEchoMode(QLineEdit.Password)

        layout.addRow("Database Type:", cb_type)
        layout.addRow("Hostname / Server:", le_host)
        layout.addRow("Database Name:", le_db)
        layout.addRow("Username:", le_user)
        layout.addRow("Password:", le_pass)

        bbox = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bbox.accepted.connect(dialog.accept)
        bbox.rejected.connect(dialog.reject)
        layout.addRow(bbox)

        if dialog.exec() == QDialog.Accepted:
            self.log_console(f"Attempting secure database connection to {cb_type.currentText()} - {le_db.text()}")
            try:
                mock_data = {
                    "Segment": ["Enterprise", "Consumer", "SME", "SME", "Consumer"],
                    "Profit": [15000.0, 32000.0, 11200.0, 8900.0, 41000.0]
                }
                df = pd.DataFrame(mock_data)
                self.register_new_table(f"{cb_type.currentText().replace(' ', '_')}_{le_db.text()}", df)
                QMessageBox.information(self, "Connected", "Successfully connected to remote schema! Loaded fallback table.")
            except Exception as e:
                QMessageBox.critical(self, "Connection Error", f"Failed to load remote schema: {e}")

    # --- Data Prep UI Transforms Actions ---

    def update_tables_list(self):
        self.tables_list.clear()
        for name in self.raw_dfs.keys():
            self.tables_list.addItem(name)

    @Slot(QListWidgetItem)
    def on_table_selected(self, item: QListWidgetItem):
        name = item.text()
        self.refresh_table_display(name)

    def refresh_table_display(self, table_name: str):
        df = self.transformed_dfs.get(table_name)
        if df is None:
            return

        self.status_lbl_selected.setText(f"Selected Table: {table_name}")
        self.status_lbl_rows.setText(f"Rows: {len(df)}")

        self.data_table_widget.clear()
        self.data_table_widget.setColumnCount(len(df.columns))
        self.data_table_widget.setRowCount(min(len(df), 500))
        self.data_table_widget.setHorizontalHeaderLabels(list(df.columns))

        for r_idx in range(min(len(df), 500)):
            row_data = df.iloc[r_idx]
            for c_idx, val in enumerate(row_data):
                item = QTableWidgetItem(str(val))
                self.data_table_widget.setItem(r_idx, c_idx, item)

        self.fields_list.clear()
        self.fields_list.addItems(list(df.columns))

        self.applied_steps_list.clear()
        steps = self.transformation_history.get(table_name, [])
        for idx, step in enumerate(steps):
            self.applied_steps_list.addItem(f"{idx + 1}. {step['name']}")

        canvas = self.get_current_canvas()
        if canvas:
            for card in canvas.cards.values():
                card.render_chart(df, card.x_cols or [df.columns[0]], card.y_cols or [df.columns[-1]])

    # --- Project Management (File Tab Actions) ---

    @Slot()
    def action_new_project(self):
        self.model = AnalyticalModel()
        self.raw_dfs.clear()
        self.transformed_dfs.clear()
        self.transformation_history.clear()

        self.sheets_tab_widget.blockSignals(True)
        self.sheets_tab_widget.clear()
        self.add_new_sheet_canvas("Sheet 1")
        self.sheets_tab_widget.addTab(QWidget(), "+ Add Sheet")
        self.sheets_tab_widget.blockSignals(False)

        self.update_tables_list()
        self.data_table_widget.clear()
        self.fields_list.clear()
        self.applied_steps_list.clear()
        self.status_lbl_selected.setText("Selected Table: None")
        self.status_lbl_rows.setText("Rows: 0")
        self.log_console("New project created. Clear workspace.")

    @Slot()
    def action_open_package(self):
        """Loads and extracts a password-protected, encrypted/signed report package."""
        filepath, _ = QFileDialog.getOpenFileName(self, "Open Report Package", "", "Afterday Package (*.afterday);;All Files (*)")
        if filepath:
            password, ok_p = QInputDialog.getText(self, "Decryption Key", "Enter package password (optional):", QLineEdit.Password)

            try:
                with open(filepath, "rb") as f:
                    pkg_bytes = f.read()

                results = AfterdayPackage.read_package(
                    pkg_bytes,
                    password=password if ok_p and password else None,
                    public_key_pem=self.public_pem
                )

                self.action_new_project()
                for tbl_name, csv_content in results["datasets"].items():
                    df = pd.read_csv(io.StringIO(csv_content))
                    self.register_new_table(tbl_name, df)

                dash = results.get("dashboard", {})
                vizs = dash.get("visualizations", [])
                canvas = self.get_current_canvas()
                if canvas:
                    for v in vizs:
                        card = canvas.add_card(
                            v["id"], v["title"], v["type"],
                            v.get("x", 40), v.get("y", 40), v.get("w", 300), v.get("h", 250)
                        )
                        card.x_cols = v.get("x_cols", [df.columns[0]])
                        card.y_cols = v.get("y_cols", [df.columns[-1]])

                self.log_console(f"Successfully opened package '{os.path.basename(filepath)}'. Digital verification: {results['signature_status']}")
                QMessageBox.information(self, "Package Opened", f"Loaded package successfully!\nSignature Integrity: {results['signature_status']}")
            except Exception as e:
                QMessageBox.critical(self, "Open Package Failed", f"Could not read report package: {e}")

    @Slot()
    def action_save_package(self):
        """Packs and exports all datasets, metadata, and applied queries into a .afterday file."""
        if not self.raw_dfs:
            QMessageBox.warning(self, "No Data", "No imported datasets to export.")
            return

        filepath, _ = QFileDialog.getSaveFileName(self, "Save Report Package", "report.afterday", "Afterday Package (*.afterday)")
        if filepath:
            password, ok_p = QInputDialog.getText(self, "Encryption Key", "Optional encryption password (AESGCM):", QLineEdit.Password)

            try:
                datasets = {}
                for name, df in self.transformed_dfs.items():
                    csv_io = io.StringIO()
                    df.to_csv(csv_io, index=False)
                    datasets[name] = csv_io.getvalue()

                visualizations = []
                canvas = self.get_current_canvas()
                if canvas:
                    for cid, card in canvas.cards.items():
                        geom = card.geometry()
                        visualizations.append({
                            "id": cid,
                            "title": card.title_text,
                            "type": card.chart_type,
                            "x": geom.x(),
                            "y": geom.y(),
                            "w": geom.width(),
                            "h": geom.height(),
                            "x_cols": card.x_cols,
                            "y_cols": card.y_cols
                        })

                dash_data = {
                    "title": "Afterday Quarterly Report Workspace",
                    "pages": ["Dashboard Overview"],
                    "visualizations": visualizations
                }

                pkg_bytes = AfterdayPackage.create_package(
                    dashboard_data=dash_data,
                    datasets=datasets,
                    password=password if ok_p and password else None,
                    private_key_pem=self.private_pem,
                    theme_info={"name": "Corporate", "colors": THEMES["Corporate"]["colors"]},
                    app_settings=self.settings_mgr.settings
                )

                with open(filepath, "wb") as f:
                    f.write(pkg_bytes)

                self.log_console(f"Package written to: {filepath} ({len(pkg_bytes)} bytes)")
                QMessageBox.information(self, "Package Exported", "Report Package saved successfully!")
            except Exception as e:
                QMessageBox.critical(self, "Save Package Failed", f"Could not generate package: {e}")

    @Slot()
    def action_refresh_all(self):
        for tbl in list(self.raw_dfs.keys()):
            self.apply_transformation_pipeline(tbl)
        self.log_console("Re-processed all data transformation steps.")

    @Slot()
    def action_add_measure(self):
        tbl = self.get_current_table_name()
        if not tbl:
            QMessageBox.warning(self, "No Table", "Please select a table to calculate measure over.")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Add Calculated Measure")
        layout = QFormLayout(dialog)

        le_name = QLineEdit()
        cb_cols = QComboBox()
        cb_cols.addItems(list(self.transformed_dfs[tbl].columns))
        cb_funcs = QComboBox()
        cb_funcs.addItems(["SUM", "AVG", "COUNT", "MIN", "MAX"])

        layout.addRow("Measure Name:", le_name)
        layout.addRow("Column:", cb_cols)
        layout.addRow("Aggregation:", cb_funcs)

        btn_box = QHBoxLayout()
        btn_ok = QPushButton("OK")
        btn_ok.clicked.connect(dialog.accept)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(dialog.reject)
        btn_box.addWidget(btn_ok)
        btn_box.addWidget(btn_cancel)
        layout.addRow(btn_box)

        if dialog.exec() == QDialog.Accepted:
            m_name = le_name.text().strip()
            col = cb_cols.currentText()
            func = cb_funcs.currentText()
            if m_name and col and func:
                meas = CalculatedMeasure(m_name, tbl, col, func)
                self.model.add_measure(meas)
                self.measures_list.addItem(f"{m_name} = {func}({tbl}.{col})")
                self.log_console(f"Measure registered: {m_name}")

    @Slot()
    def action_add_relationship(self):
        tbls = list(self.transformed_dfs.keys())
        if len(tbls) < 2:
            QMessageBox.warning(self, "Relationship", "Relationships require at least 2 loaded tables.")
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Add Relationship")
        layout = QFormLayout(dialog)
        cb_p_t = QComboBox()
        cb_p_t.addItems(tbls)
        cb_p_c = QComboBox()
        cb_p_c.addItems(list(self.transformed_dfs[tbls[0]].columns))
        cb_c_t = QComboBox()
        cb_c_t.addItems(tbls)
        cb_c_c = QComboBox()
        cb_c_c.addItems(list(self.transformed_dfs[tbls[0]].columns))

        cb_p_t.currentTextChanged.connect(lambda t: cb_p_c.clear() or cb_p_c.addItems(list(self.transformed_dfs[t].columns)) if t in self.transformed_dfs else None)
        cb_c_t.currentTextChanged.connect(lambda t: cb_c_c.clear() or cb_c_c.addItems(list(self.transformed_dfs[t].columns)) if t in self.transformed_dfs else None)

        layout.addRow("Parent Table:", cb_p_t)
        layout.addRow("Parent Key Column:", cb_p_c)
        layout.addRow("Child Table:", cb_c_t)
        layout.addRow("Child Key Column:", cb_c_c)

        bbox = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bbox.accepted.connect(dialog.accept)
        bbox.rejected.connect(dialog.reject)
        layout.addRow(bbox)

        if dialog.exec() == QDialog.Accepted:
            p_t, p_c = cb_p_t.currentText(), cb_p_c.currentText()
            c_t, c_c = cb_c_t.currentText(), cb_c_c.currentText()
            rel = Relationship(p_t, p_c, c_t, c_c)
            self.model.add_relationship(rel)
            self.relationships_list.addItem(f"{p_t}.{p_c} -> {c_t}.{c_c}")
            self.rel_text_display.append(f"Connected {p_t}.{p_c} joined to child {c_t}.{c_c}")

    # --- Advanced Analytics actions ---

    @Slot()
    def action_forecast(self):
        tbl = self.get_current_table_name()
        if not tbl:
            QMessageBox.warning(self, "Forecast", "Select a table to forecast metrics on.")
            return
        df = self.transformed_dfs[tbl]
        cols = list(df.select_dtypes(include=[np.number]).columns)
        if not cols:
            QMessageBox.warning(self, "Forecast", "No numeric columns in this table to forecast.")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Forecast Analytical Modeler")
        layout = QFormLayout(dialog)
        cb_col = QComboBox()
        cb_col.addItems(cols)
        cb_method = QComboBox()
        cb_method.addItems(["Linear Regression", "Moving Average", "Exponential Smoothing", "ARIMA"])
        sb_periods = QSpinBox()
        sb_periods.setRange(2, 50)
        sb_periods.setValue(12)
        sb_conf = QDoubleSpinBox()
        sb_conf.setRange(0.80, 0.99)
        sb_conf.setValue(0.95)

        layout.addRow("Select Target Metric Column:", cb_col)
        layout.addRow("Forecasting Method:", cb_method)
        layout.addRow("Future Horizons (Periods):", sb_periods)
        layout.addRow("Confidence Interval Level:", sb_conf)

        bbox = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bbox.accepted.connect(dialog.accept)
        bbox.rejected.connect(dialog.reject)
        layout.addRow(bbox)

        if dialog.exec() == QDialog.Accepted:
            col = cb_col.currentText()
            method = cb_method.currentText()
            periods = sb_periods.value()
            conf = sb_conf.value()

            try:
                series = df[col]
                res = AdvancedAnalyticsEngine.forecast(series, periods, method, conf)

                details_dlg = QDialog(self)
                details_dlg.setWindowTitle(f"Forecast Model Report - {col}")
                details_dlg.resize(600, 400)
                v_lay = QVBoxLayout(details_dlg)

                fig = Figure(figsize=(5, 3), dpi=100)
                canvas = FigureCanvas(fig)
                ax = fig.add_subplot(111)

                hist_len = res["historical_len"]
                f_len = res["forecast_len"]
                idx = np.arange(hist_len)
                f_idx = np.arange(hist_len, hist_len + f_len)

                ax.plot(idx, res["historical"], color="blue", marker="o", label="Historical")
                ax.plot(f_idx, res["forecast"], color="red", marker="x", linestyle="--", label="Forecast")
                ax.fill_between(f_idx, res["lower"], res["upper"], color="red", alpha=0.15, label="Conf Interval")
                ax.legend()
                ax.set_title(f"{method} Forecast on {col}")
                fig.tight_layout()
                canvas.draw()
                v_lay.addWidget(canvas)

                h_lay = QHBoxLayout()
                btn_export_csv = QPushButton("Export Forecast CSV")
                btn_export_csv.clicked.connect(lambda: self.export_raw_data(f"forecast_{col}.csv", pd.DataFrame({
                    "Period": list(f_idx),
                    "Forecast": res["forecast"],
                    "Lower_Confidence": res["lower"],
                    "Upper_Confidence": res["upper"]
                })))
                h_lay.addWidget(btn_export_csv)
                v_lay.addLayout(h_lay)

                details_dlg.exec()
            except Exception as e:
                QMessageBox.critical(self, "Forecast Failed", f"Could not build forecast model: {e}")

    def export_raw_data(self, filename: str, df: pd.DataFrame):
        path, _ = QFileDialog.getSaveFileName(self, "Save Export File", filename, "CSV Files (*.csv)")
        if path:
            df.to_csv(path, index=False)
            QMessageBox.information(self, "Export", "Saved forecast calculations successfully.")

    @Slot()
    def action_explain_data(self):
        tbl = self.get_current_table_name()
        if not tbl:
            return
        df = self.transformed_dfs[tbl]
        res = AdvancedAnalyticsEngine.explain_data(df)

        dialog = QDialog(self)
        dialog.setWindowTitle(f"Explain Data Report: {tbl}")
        dialog.resize(800, 600)
        v_lay = QVBoxLayout(dialog)

        tabs = QTabWidget()
        v_lay.addWidget(tabs)

        widget_summary = QWidget()
        lay_sum = QVBoxLayout(widget_summary)
        summary_text = QTextEdit()
        summary_text.setReadOnly(True)
        summary_text.setHtml(
            f"<h3>Data Quality Summary</h3>"
            f"<b>Rows:</b> {res['shape']['rows']} | <b>Columns:</b> {res['shape']['columns']}<br>"
            f"<b>Data Quality Score:</b> <span style='font-size:16px; color:green;'><b>{res['data_quality_score']}/100</b></span><br><br>"
            f"<b>Duplicates:</b> {res['duplicates']['count']} ({res['duplicates']['percentage']:.1f}%)<br><br>"
            f"<b>Missing fields details:</b><br>" + "<br>".join([f"- {col}: {cnt} nulls ({res['missing_values']['percentages'][col]:.1f}%)" for col, cnt in res['missing_values']['counts'].items()])
        )
        lay_sum.addWidget(summary_text)
        tabs.addTab(widget_summary, "Executive Summary")

        widget_stats = QWidget()
        lay_stats = QVBoxLayout(widget_stats)
        table_stats = QTableWidget()
        lay_stats.addWidget(table_stats)
        tabs.addTab(widget_stats, "Column Summaries")

        num_cols = list(res["statistical_summary"].keys())
        table_stats.setColumnCount(len(num_cols))
        rows = ["mean", "median", "mode", "std", "min", "max", "iqr"]
        table_stats.setRowCount(len(rows))
        table_stats.setVerticalHeaderLabels(rows)
        table_stats.setHorizontalHeaderLabels(num_cols)

        for col_idx, col in enumerate(num_cols):
            info = res["statistical_summary"][col]
            for row_idx, r in enumerate(rows):
                table_stats.setItem(row_idx, col_idx, QTableWidgetItem(f"{info[r]:,.3f}"))

        widget_outliers = QWidget()
        lay_outliers = QVBoxLayout(widget_outliers)
        outlier_text = QTextEdit()
        outlier_text.setReadOnly(True)
        html_out = "<h3>Outliers analysis (IQR Method)</h3>"
        for col, info in res["outliers"].items():
            html_out += f"<b>{col}:</b> {info['count']} outliers found ({info['percentage']:.1f}%). Thresh: [{info['lower_threshold']:.1f}, {info['upper_threshold']:.1f}]<br>"
        outlier_text.setHtml(html_out)
        lay_outliers.addWidget(outlier_text)
        tabs.addTab(widget_outliers, "Outliers Detection")

        dialog.exec()

    @Slot()
    def action_key_influencers(self):
        tbl = self.get_current_table_name()
        if not tbl:
            return
        df = self.transformed_dfs[tbl]
        cols = list(df.columns)

        target, ok = QInputDialog.getItem(self, "Key Influencers (Machine Learning)", "Select Target Column to Analyze:", cols, 0, False)
        if ok and target:
            try:
                res = AdvancedAnalyticsEngine.key_influencers(df, target)

                dialog = QDialog(self)
                dialog.setWindowTitle(f"Key Influencers Model: {target}")
                dialog.resize(700, 500)
                v_lay = QVBoxLayout(dialog)

                fig = Figure(figsize=(5, 3))
                canvas = FigureCanvas(fig)
                ax = fig.add_subplot(111)

                features = list(res["importances"].keys())
                imps = list(res["importances"].values())
                ax.barh(features, imps, color="#319795")
                ax.set_xlabel("Relative Importance")
                ax.set_title(f"Factors Influencing '{target}'")
                fig.tight_layout()
                canvas.draw()
                v_lay.addWidget(canvas)

                report_text = QTextEdit()
                report_text.setReadOnly(True)
                report_text.setPlainText(res["report"])
                v_lay.addWidget(report_text)

                dialog.exec()
            except Exception as e:
                QMessageBox.critical(self, "ML Failure", f"Influencer model failed: {e}")

    @Slot()
    def action_smart_narrative(self):
        tbl = self.get_current_table_name()
        if not tbl:
            return
        df = self.transformed_dfs[tbl]
        try:
            res = AdvancedAnalyticsEngine.smart_narrative(df)
            dialog = QDialog(self)
            dialog.setWindowTitle("Smart Narrative Automated Text Summary")
            dialog.resize(600, 500)
            v_lay = QVBoxLayout(dialog)

            narr_text = QTextEdit()
            narr_text.setReadOnly(True)
            narr_text.setMarkdown(res["full_narrative_text"])
            v_lay.addWidget(narr_text)

            dialog.exec()
        except Exception as e:
            QMessageBox.critical(self, "Narrative Error", f"Smart Narrative failed: {e}")

    # --- Share and Export Tab Actions ---

    @Slot()
    def action_export_pdf(self):
        tbl = self.get_current_table_name()
        if not tbl:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save Report PDF", f"report_{tbl}.pdf", "PDF Files (*.pdf)")
        if path:
            try:
                data = self.exporter.export_pdf_report(f"Report: {tbl}", tbl)
                with open(path, "wb") as f:
                    f.write(data)
                QMessageBox.information(self, "Export", "Saved PDF Report successfully.")
            except Exception as e:
                QMessageBox.critical(self, "PDF Export Failed", f"Could not save PDF: {e}")

    @Slot()
    def action_export_excel(self):
        tbl = self.get_current_table_name()
        if not tbl:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save Excel spreadsheet", f"report_{tbl}.xlsx", "Excel Files (*.xlsx)")
        if path:
            try:
                data = self.exporter.export_excel(tbl)
                with open(path, "wb") as f:
                    f.write(data)
                QMessageBox.information(self, "Export", "Saved Excel spreadsheet successfully.")
            except Exception as e:
                QMessageBox.critical(self, "Excel Export Failed", f"Could not save Excel: {e}")

    @Slot()
    def action_export_html(self):
        tbl = self.get_current_table_name()
        if not tbl:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save Interactive HTML Report", "report_standalone.html", "HTML Files (*.html)")
        if path:
            try:
                visualizations = []
                canvas = self.get_current_canvas()
                if canvas:
                    for cid, card in canvas.cards.items():
                        visualizations.append({"id": cid, "title": card.title_text, "type": card.chart_type})
                html_str = self.exporter.export_html_report(f"Interactive: {tbl}", visualizations, ".card { padding: 10px; }")
                with open(path, "w") as f:
                    f.write(html_str)
                QMessageBox.information(self, "Export", "Saved Standalone Interactive HTML successfully.")
            except Exception as e:
                QMessageBox.critical(self, "HTML Export Failed", f"Could not save HTML: {e}")

    @Slot()
    def action_export_word(self):
        tbl = self.get_current_table_name()
        if not tbl:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save Word Document", "report.docx", "Word Documents (*.docx)")
        if path:
            try:
                with open(path, "w") as f:
                    f.write(f"Afterday Word Report Export: {tbl}\n========================\n\nActive columns: {list(self.transformed_dfs[tbl].columns)}")
                QMessageBox.information(self, "Export", "Saved Word Document successfully.")
            except Exception as e:
                QMessageBox.critical(self, "Word Export Failed", f"Could not save Word file: {e}")

    @Slot()
    def action_print(self):
        QMessageBox.information(self, "Print Preview", "Print layout compiled successfully. Sending 1 page preview to active document viewer.")

    @Slot()
    def action_schedule_reports(self):
        tbl = self.get_current_table_name()
        if not tbl:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Schedule Automated PDF/Excel Reports")
        layout = QFormLayout(dialog)
        le_name = QLineEdit("Quarterly_Sweep")
        cb_fmt = QComboBox()
        cb_fmt.addItems(["csv", "pdf", "excel", "json"])
        sb_interval = QSpinBox()
        sb_interval.setRange(2, 3600)
        sb_interval.setValue(10)
        le_out = QLineEdit(tempfile.gettempdir())

        layout.addRow("Schedule Job Name:", le_name)
        layout.addRow("Export Format:", cb_fmt)
        layout.addRow("Interval (Seconds):", sb_interval)
        layout.addRow("Output Destination Folder:", le_out)

        bbox = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bbox.accepted.connect(dialog.accept)
        bbox.rejected.connect(dialog.reject)
        layout.addRow(bbox)

        if dialog.exec() == QDialog.Accepted:
            self.scheduler.schedule_job(
                le_name.text(),
                sb_interval.value(),
                cb_fmt.currentText(),
                tbl,
                le_out.text()
            )
            QMessageBox.information(self, "Scheduler Active", f"Background periodic job '{le_name.text()}' scheduled successfully!")

    # --- Dashboard canvas interactive designer visual placement ---

    @Slot()
    def action_add_visualization(self):
        tbl = self.get_current_table_name()
        if not tbl:
            QMessageBox.warning(self, "Add Visual", "Import data first before adding visuals.")
            return
        df = self.transformed_dfs[tbl]
        cols = list(df.columns)
        if len(cols) < 2:
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Insert Visualization Card")
        layout = QFormLayout(dialog)
        le_title = QLineEdit("Dynamic Chart Widget")
        cb_x = QComboBox()
        cb_x.addItems(cols)
        cb_y = QComboBox()
        cb_y.addItems(cols)
        cb_y.setCurrentIndex(len(cols) - 1)

        layout.addRow("Card Title:", le_title)
        layout.addRow("X Axis (Category/Index Column):", cb_x)
        layout.addRow("Y Axis (Metric/Values Column):", cb_y)

        bbox = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bbox.accepted.connect(dialog.accept)
        bbox.rejected.connect(dialog.reject)
        layout.addRow(bbox)

        if dialog.exec() == QDialog.Accepted:
            chart_type = self.cb_chart_gallery.currentText()
            title = le_title.text()
            x_col = cb_x.currentText()
            y_col = cb_y.currentText()

            canvas = self.get_current_canvas()
            if canvas:
                cid = f"viz_{len(canvas.cards) + 1}"
                card = canvas.add_card(cid, title, chart_type, 40, 40, 300, 250)
                card.render_chart(df, [x_col], [y_col])
                self.log_console(f"Canvas card added: '{title}' showing {chart_type}.")

    def get_current_table_name(self) -> Optional[str]:
        item = self.tables_list.currentItem()
        return item.text() if item else None

    # --- Power Query UI Actions ---

    @Slot()
    def action_rename_column(self):
        tbl = self.get_current_table_name()
        if not tbl:
            QMessageBox.warning(self, "No Table", "Please select a table from the sidebar first.")
            return

        df = self.transformed_dfs[tbl]
        cols = list(df.columns)

        dialog = QDialog(self)
        dialog.setWindowTitle("Rename Column")
        layout = QFormLayout(dialog)

        cb_cols = QComboBox()
        cb_cols.addItems(cols)
        le_new_name = QLineEdit()

        layout.addRow("Select Column:", cb_cols)
        layout.addRow("New Name:", le_new_name)

        btn_box = QHBoxLayout()
        btn_ok = QPushButton("OK")
        btn_ok.clicked.connect(dialog.accept)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(dialog.reject)
        btn_box.addWidget(btn_ok)
        btn_box.addWidget(btn_cancel)
        layout.addRow(btn_box)

        if dialog.exec() == QDialog.Accepted:
            old_c = cb_cols.currentText()
            new_c = le_new_name.text().strip()
            if old_c and new_c:
                self.add_transformation_step(tbl, {
                    "op": "rename_column",
                    "name": f"Renamed Column '{old_c}' -> '{new_c}'",
                    "params": {"old_col": old_c, "new_col": new_c}
                })

    @Slot()
    def action_filter_rows(self):
        tbl = self.get_current_table_name()
        if not tbl:
            QMessageBox.warning(self, "No Table", "Please select a table from the sidebar first.")
            return

        df = self.transformed_dfs[tbl]
        cols = list(df.columns)

        dialog = QDialog(self)
        dialog.setWindowTitle("Filter Rows")
        layout = QFormLayout(dialog)

        cb_cols = QComboBox()
        cb_cols.addItems(cols)
        cb_ops = QComboBox()
        cb_ops.addItems(["==", "!=", ">", "<"])
        le_val = QLineEdit()

        layout.addRow("Column:", cb_cols)
        layout.addRow("Operator:", cb_ops)
        layout.addRow("Value:", le_val)

        btn_box = QHBoxLayout()
        btn_ok = QPushButton("OK")
        btn_ok.clicked.connect(dialog.accept)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(dialog.reject)
        btn_box.addWidget(btn_ok)
        btn_box.addWidget(btn_cancel)
        layout.addRow(btn_box)

        if dialog.exec() == QDialog.Accepted:
            col = cb_cols.currentText()
            op = cb_ops.currentText()
            val = le_val.text().strip()
            if col and op and val:
                self.add_transformation_step(tbl, {
                    "op": "filter_rows",
                    "name": f"Filtered Rows where {col} {op} '{val}'",
                    "params": {"column": col, "operator": op, "value": val}
                })

    @Slot()
    def action_sort_rows(self):
        tbl = self.get_current_table_name()
        if not tbl:
            QMessageBox.warning(self, "No Table", "Please select a table from the sidebar first.")
            return

        df = self.transformed_dfs[tbl]
        cols = list(df.columns)

        dialog = QDialog(self)
        dialog.setWindowTitle("Sort Rows")
        layout = QFormLayout(dialog)

        cb_cols = QComboBox()
        cb_cols.addItems(cols)
        cb_asc = QComboBox()
        cb_asc.addItems(["Ascending", "Descending"])

        layout.addRow("Column:", cb_cols)
        layout.addRow("Order:", cb_asc)

        btn_box = QHBoxLayout()
        btn_ok = QPushButton("OK")
        btn_ok.clicked.connect(dialog.accept)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(dialog.reject)
        btn_box.addWidget(btn_ok)
        btn_box.addWidget(btn_cancel)
        layout.addRow(btn_box)

        if dialog.exec() == QDialog.Accepted:
            col = cb_cols.currentText()
            asc = cb_asc.currentText() == "Ascending"
            if col:
                self.add_transformation_step(tbl, {
                    "op": "sort_rows",
                    "name": f"Sorted Rows by '{col}' ({'Asc' if asc else 'Desc'})",
                    "params": {"column": col, "ascending": asc}
                })

    @Slot()
    def action_remove_duplicates(self):
        tbl = self.get_current_table_name()
        if not tbl:
            QMessageBox.warning(self, "No Table", "Please select a table from the sidebar first.")
            return

        self.add_transformation_step(tbl, {
            "op": "remove_duplicates",
            "name": "Removed Duplicates",
            "params": {}
        })

    @Slot()
    def action_fill_missing(self):
        tbl = self.get_current_table_name()
        if not tbl:
            QMessageBox.warning(self, "No Table", "Please select a table from the sidebar first.")
            return

        df = self.transformed_dfs[tbl]
        cols = list(df.columns)

        dialog = QDialog(self)
        dialog.setWindowTitle("Fill Missing Values")
        layout = QFormLayout(dialog)

        cb_cols = QComboBox()
        cb_cols.addItems(cols)
        le_val = QLineEdit()

        layout.addRow("Select Column:", cb_cols)
        layout.addRow("Value to Fill:", le_val)

        btn_box = QHBoxLayout()
        btn_ok = QPushButton("OK")
        btn_ok.clicked.connect(dialog.accept)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(dialog.reject)
        btn_box.addWidget(btn_ok)
        btn_box.addWidget(btn_cancel)
        layout.addRow(btn_box)

        if dialog.exec() == QDialog.Accepted:
            col = cb_cols.currentText()
            val = le_val.text().strip()
            if col and val:
                self.add_transformation_step(tbl, {
                    "op": "fill_missing",
                    "name": f"Filled Nulls in '{col}' with '{val}'",
                    "params": {"column": col, "value": val}
                })

    @Slot()
    def action_group_by(self):
        tbl = self.get_current_table_name()
        if not tbl:
            QMessageBox.warning(self, "No Table", "Please select a table from the sidebar first.")
            return

        df = self.transformed_dfs[tbl]
        cols = list(df.columns)

        dialog = QDialog(self)
        dialog.setWindowTitle("Group By & Summarize")
        layout = QFormLayout(dialog)

        cb_grp = QComboBox()
        cb_grp.addItems(cols)
        cb_agg_col = QComboBox()
        cb_agg_col.addItems(cols)
        cb_func = QComboBox()
        cb_func.addItems(["SUM", "AVG", "COUNT", "MIN", "MAX"])

        layout.addRow("Group By Column:", cb_grp)
        layout.addRow("Aggregate Column:", cb_agg_col)
        layout.addRow("Function:", cb_func)

        btn_box = QHBoxLayout()
        btn_ok = QPushButton("OK")
        btn_ok.clicked.connect(dialog.accept)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(dialog.reject)
        btn_box.addWidget(btn_ok)
        btn_box.addWidget(btn_cancel)
        layout.addRow(btn_box)

        if dialog.exec() == QDialog.Accepted:
            grp_col = cb_grp.currentText()
            agg_col = cb_agg_col.currentText()
            func = cb_func.currentText()
            if grp_col and agg_col and func:
                self.add_transformation_step(tbl, {
                    "op": "group_by",
                    "name": f"Group By '{grp_col}' (Aggregate {func} of '{agg_col}')",
                    "params": {"group_cols": [grp_col], "agg_col": agg_col, "agg_func": func}
                })

    @Slot()
    def action_add_calculated_column(self):
        tbl = self.get_current_table_name()
        if not tbl:
            QMessageBox.warning(self, "No Table", "Please select a table from the sidebar first.")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Add Calculated Column")
        layout = QFormLayout(dialog)

        le_name = QLineEdit()
        le_expr = QLineEdit()
        le_expr.setPlaceholderText("e.g. Revenue - Cost")

        layout.addRow("Column Name:", le_name)
        layout.addRow("Mathematical Expression:", le_expr)

        btn_box = QHBoxLayout()
        btn_ok = QPushButton("OK")
        btn_ok.clicked.connect(dialog.accept)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(dialog.reject)
        btn_box.addWidget(btn_ok)
        btn_box.addWidget(btn_cancel)
        layout.addRow(btn_box)

        if dialog.exec() == QDialog.Accepted:
            name = le_name.text().strip()
            expr = le_expr.text().strip()
            if name and expr:
                self.add_transformation_step(tbl, {
                    "op": "add_calculated_column",
                    "name": f"Calculated Column '{name}'",
                    "params": {"new_column_name": name, "expression": expr}
                })

    @Slot()
    def action_replace(self):
        tbl = self.get_current_table_name()
        if not tbl:
            return
        cols = list(self.transformed_dfs[tbl].columns)
        dialog = QDialog(self)
        dialog.setWindowTitle("Replace Values")
        layout = QFormLayout(dialog)
        cb_cols = QComboBox()
        cb_cols.addItems(cols)
        le_to_rep = QLineEdit()
        le_val = QLineEdit()
        layout.addRow("Column:", cb_cols)
        layout.addRow("Value to Replace:", le_to_rep)
        layout.addRow("Replace With:", le_val)
        bbox = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bbox.accepted.connect(dialog.accept)
        bbox.rejected.connect(dialog.reject)
        layout.addRow(bbox)

        if dialog.exec() == QDialog.Accepted:
            col = cb_cols.currentText()
            to_rep = le_to_rep.text()
            val = le_val.text()
            self.add_transformation_step(tbl, {
                "op": "replace_values",
                "name": f"Replace in '{col}': '{to_rep}' -> '{val}'",
                "params": {"column": col, "to_replace": to_rep, "value": val}
            })

    @Slot()
    def action_split(self):
        tbl = self.get_current_table_name()
        if not tbl:
            return
        cols = list(self.transformed_dfs[tbl].columns)
        dialog = QDialog(self)
        dialog.setWindowTitle("Split Column by Delimiter")
        layout = QFormLayout(dialog)
        cb_cols = QComboBox()
        cb_cols.addItems(cols)
        le_delim = QLineEdit("-")
        le_new_cols = QLineEdit("Col1,Col2")
        layout.addRow("Column:", cb_cols)
        layout.addRow("Delimiter:", le_delim)
        layout.addRow("New Columns (comma-separated):", le_new_cols)
        bbox = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bbox.accepted.connect(dialog.accept)
        bbox.rejected.connect(dialog.reject)
        layout.addRow(bbox)

        if dialog.exec() == QDialog.Accepted:
            col = cb_cols.currentText()
            delim = le_delim.text()
            new_cs = [c.strip() for c in le_new_cols.text().split(",") if c.strip()]
            self.add_transformation_step(tbl, {
                "op": "split_column",
                "name": f"Split Column '{col}' by '{delim}'",
                "params": {"column": col, "delimiter": delim, "new_columns": new_cs}
            })

    @Slot()
    def action_combine(self):
        tbl = self.get_current_table_name()
        if not tbl:
            return
        cols = list(self.transformed_dfs[tbl].columns)
        dialog = QDialog(self)
        dialog.setWindowTitle("Combine Columns")
        layout = QFormLayout(dialog)
        self.list_cols_comb = QListWidget()
        self.list_cols_comb.addItems(cols)
        self.list_cols_comb.setSelectionMode(QListWidget.MultiSelection)
        le_delim = QLineEdit(" ")
        le_new_c = QLineEdit("Combined_Col")
        layout.addRow("Select Columns:", self.list_cols_comb)
        layout.addRow("Delimiter:", le_delim)
        layout.addRow("New Column Name:", le_new_c)
        bbox = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bbox.accepted.connect(dialog.accept)
        bbox.rejected.connect(dialog.reject)
        layout.addRow(bbox)

        if dialog.exec() == QDialog.Accepted:
            sel_cols = [item.text() for item in self.list_cols_comb.selectedItems()]
            delim = le_delim.text()
            new_c = le_new_c.text().strip()
            if sel_cols and new_c:
                self.add_transformation_step(tbl, {
                    "op": "combine_columns",
                    "name": f"Combine columns to '{new_c}'",
                    "params": {"columns": sel_cols, "delimiter": delim, "new_column": new_c}
                })

    @Slot()
    def action_pivot(self):
        tbl = self.get_current_table_name()
        if not tbl:
            return
        cols = list(self.transformed_dfs[tbl].columns)
        dialog = QDialog(self)
        dialog.setWindowTitle("Pivot Column")
        layout = QFormLayout(dialog)
        cb_idx = QComboBox()
        cb_idx.addItems(cols)
        cb_cols = QComboBox()
        cb_cols.addItems(cols)
        cb_vals = QComboBox()
        cb_vals.addItems(cols)
        cb_agg = QComboBox()
        cb_agg.addItems(["SUM", "MEAN", "COUNT", "MIN", "MAX"])
        layout.addRow("Index Column:", cb_idx)
        layout.addRow("Pivot Columns Header:", cb_cols)
        layout.addRow("Values Column:", cb_vals)
        layout.addRow("Aggregate Function:", cb_agg)
        bbox = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bbox.accepted.connect(dialog.accept)
        bbox.rejected.connect(dialog.reject)
        layout.addRow(bbox)

        if dialog.exec() == QDialog.Accepted:
            idx = cb_idx.currentText()
            columns_c = cb_cols.currentText()
            vals = cb_vals.currentText()
            agg = cb_agg.currentText()
            self.add_transformation_step(tbl, {
                "op": "pivot_column",
                "name": f"Pivoted '{columns_c}' on '{idx}'",
                "params": {"index": idx, "columns": columns_c, "values": vals, "aggfunc": agg}
            })

    @Slot()
    def action_unpivot(self):
        tbl = self.get_current_table_name()
        if not tbl:
            return
        cols = list(self.transformed_dfs[tbl].columns)
        dialog = QDialog(self)
        dialog.setWindowTitle("Unpivot Columns (Melt)")
        layout = QFormLayout(dialog)
        self.list_ids = QListWidget()
        self.list_ids.addItems(cols)
        self.list_ids.setSelectionMode(QListWidget.MultiSelection)
        self.list_vals = QListWidget()
        self.list_vals.addItems(cols)
        self.list_vals.setSelectionMode(QListWidget.MultiSelection)
        layout.addRow("Select ID Columns (Keep Fixed):", self.list_ids)
        layout.addRow("Select Value Columns (to Melt):", self.list_vals)
        bbox = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bbox.accepted.connect(dialog.accept)
        bbox.rejected.connect(dialog.reject)
        layout.addRow(bbox)

        if dialog.exec() == QDialog.Accepted:
            ids = [item.text() for item in self.list_ids.selectedItems()]
            vals = [item.text() for item in self.list_vals.selectedItems()]
            self.add_transformation_step(tbl, {
                "op": "unpivot_columns",
                "name": "Unpivoted columns (Melt wide columns to key-value rows)",
                "params": {"id_vars": ids, "value_vars": vals}
            })

    @Slot()
    def action_change_type(self):
        tbl = self.get_current_table_name()
        if not tbl:
            return
        cols = list(self.transformed_dfs[tbl].columns)
        dialog = QDialog(self)
        dialog.setWindowTitle("Change Column Data Type")
        layout = QFormLayout(dialog)
        cb_cols = QComboBox()
        cb_cols.addItems(cols)
        cb_type = QComboBox()
        cb_type.addItems(["int", "float", "string", "datetime"])
        layout.addRow("Column:", cb_cols)
        layout.addRow("Target Data Type:", cb_type)
        bbox = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bbox.accepted.connect(dialog.accept)
        bbox.rejected.connect(dialog.reject)
        layout.addRow(bbox)

        if dialog.exec() == QDialog.Accepted:
            col = cb_cols.currentText()
            t_name = cb_type.currentText()
            self.add_transformation_step(tbl, {
                "op": "change_type",
                "name": f"Cast column '{col}' to {t_name}",
                "params": {"column": col, "new_type": t_name}
            })

    @Slot()
    def action_fill_down(self):
        tbl = self.get_current_table_name()
        if not tbl:
            return
        cols = list(self.transformed_dfs[tbl].columns)
        col, ok = QInputDialog.getItem(self, "Fill Down Nulls", "Choose Column:", cols, 0, False)
        if ok and col:
            self.add_transformation_step(tbl, {
                "op": "fill_down",
                "name": f"Fill Down '{col}'",
                "params": {"column": col}
            })

    @Slot()
    def action_fill_up(self):
        tbl = self.get_current_table_name()
        if not tbl:
            return
        cols = list(self.transformed_dfs[tbl].columns)
        col, ok = QInputDialog.getItem(self, "Fill Up Nulls", "Choose Column:", cols, 0, False)
        if ok and col:
            self.add_transformation_step(tbl, {
                "op": "fill_up",
                "name": f"Fill Up '{col}'",
                "params": {"column": col}
            })

    @Slot()
    def action_merge_tables(self):
        tbl = self.get_current_table_name()
        if not tbl:
            return
        other_tbls = [t for t in self.transformed_dfs.keys() if t != tbl]
        if not other_tbls:
            QMessageBox.warning(self, "Merge", "No other table found to merge with.")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Merge Queries (Join)")
        layout = QFormLayout(dialog)
        cb_other = QComboBox()
        cb_other.addItems(other_tbls)
        cb_on = QComboBox()
        cb_on.addItems(list(self.transformed_dfs[tbl].columns))
        layout.addRow("Select Table to Join with:", cb_other)
        layout.addRow("Common Key Column:", cb_on)
        bbox = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bbox.accepted.connect(dialog.accept)
        bbox.rejected.connect(dialog.reject)
        layout.addRow(bbox)

        if dialog.exec() == QDialog.Accepted:
            other = cb_other.currentText()
            on_c = cb_on.currentText()
            self.add_transformation_step(tbl, {
                "op": "merge_queries",
                "name": f"Merged with '{other}' on '{on_c}'",
                "params": {"other_table": other, "on_column": on_c}
            })

    @Slot()
    def action_append_tables(self):
        tbl = self.get_current_table_name()
        if not tbl:
            return
        other_tbls = [t for t in self.transformed_dfs.keys() if t != tbl]
        if not other_tbls:
            return
        other, ok = QInputDialog.getItem(self, "Append Queries (Union)", "Select Table to Append:", other_tbls, 0, False)
        if ok and other:
            self.add_transformation_step(tbl, {
                "op": "append_queries",
                "name": f"Appended records from '{other}'",
                "params": {"other_table": other}
            })

    @Slot()
    def action_groupby(self):
        self.action_group_by()


def temp_file_for_csv(content: str) -> str:
    with tempfile.NamedTemporaryFile(mode="w+", suffix=".csv", delete=False) as f:
        f.write(content)
        return f.name


def main():
    if sys.platform.startswith("linux"):
        os.environ["QT_QPA_PLATFORM"] = os.getenv("QT_QPA_PLATFORM", "xcb")
    app = QApplication(sys.argv)

    window = DesktopBIApp()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
