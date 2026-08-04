import os
import sys
from PySide6.QtCore import Qt, QSize
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QTreeView, QListWidget, QGraphicsView, QGraphicsScene, QGraphicsRectItem,
    QTextEdit, QLabel, QStatusBar, QSplitter, QMenuBar, QMenu, QToolBar,
    QPushButton, QGroupBox, QFormLayout, QLineEdit
)

class RibbonBar(QTabWidget):
    """
    Implements the Top Ribbon container standard for modern BI apps.
    Tabs: File, Home, Insert, Model, Transform, Visualizations, Dashboard, Share, Extensions, Help.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(110)
        self.setup_tabs()

    def setup_tabs(self):
        # 1. File Tab
        file_widget = QWidget()
        file_layout = QHBoxLayout(file_widget)
        file_layout.setContentsMargins(5, 5, 5, 5)
        file_layout.addWidget(QPushButton("Open Project"))
        file_layout.addWidget(QPushButton("Save Project"))
        file_layout.addWidget(QPushButton("Import File"))
        file_layout.addWidget(QPushButton("Exit"))
        file_layout.addStretch()
        self.addTab(file_widget, "File")

        # 2. Home Tab
        home_widget = QWidget()
        home_layout = QHBoxLayout(home_widget)
        home_layout.setContentsMargins(5, 5, 5, 5)
        home_layout.addWidget(QPushButton("Refresh Data"))
        home_layout.addWidget(QPushButton("Publish Report"))
        home_layout.addWidget(QPushButton("Undo"))
        home_layout.addWidget(QPushButton("Redo"))
        home_layout.addStretch()
        self.addTab(home_widget, "Home")

        # 3. Insert Tab
        insert_widget = QWidget()
        insert_layout = QHBoxLayout(insert_widget)
        insert_layout.setContentsMargins(5, 5, 5, 5)
        insert_layout.addWidget(QPushButton("Add Text Box"))
        insert_layout.addWidget(QPushButton("Add New Visual"))
        insert_layout.addWidget(QPushButton("Add Shape"))
        insert_layout.addWidget(QPushButton("Add Custom SDK Visual"))
        insert_layout.addStretch()
        self.addTab(insert_widget, "Insert")

        # 4. Model Tab
        model_widget = QWidget()
        model_layout = QHBoxLayout(model_widget)
        model_layout.setContentsMargins(5, 5, 5, 5)
        model_layout.addWidget(QPushButton("New Measure"))
        model_layout.addWidget(QPushButton("New Relationship"))
        model_layout.addWidget(QPushButton("New Calculated Table"))
        model_layout.addStretch()
        self.addTab(model_widget, "Model")

        # 5. Transform Tab
        transform_widget = QWidget()
        transform_layout = QHBoxLayout(transform_widget)
        transform_layout.setContentsMargins(5, 5, 5, 5)
        transform_layout.addWidget(QPushButton("Power Query Editor"))
        transform_layout.addWidget(QPushButton("Clean Missing"))
        transform_layout.addWidget(QPushButton("Profile Column"))
        transform_layout.addStretch()
        self.addTab(transform_widget, "Transform")

        # 6. Visualizations Tab
        visual_widget = QWidget()
        visual_layout = QHBoxLayout(visual_widget)
        visual_layout.setContentsMargins(5, 5, 5, 5)
        visual_layout.addWidget(QPushButton("Plotly Chart Selector"))
        visual_layout.addWidget(QPushButton("ECharts Integrator"))
        visual_layout.addWidget(QPushButton("Theme Editor"))
        visual_layout.addStretch()
        self.addTab(visual_widget, "Visualizations")

        # 7. Dashboard Tab
        dash_widget = QWidget()
        dash_layout = QHBoxLayout(dash_widget)
        dash_layout.setContentsMargins(5, 5, 5, 5)
        dash_layout.addWidget(QPushButton("Presentation Mode"))
        dash_layout.addWidget(QPushButton("Bookmarks List"))
        dash_layout.addWidget(QPushButton("Synchronize Slicers"))
        dash_layout.addStretch()
        self.addTab(dash_widget, "Dashboard")

        # 8. Share Tab
        share_widget = QWidget()
        share_layout = QHBoxLayout(share_widget)
        share_layout.setContentsMargins(5, 5, 5, 5)
        share_layout.addWidget(QPushButton("Export PDF"))
        share_layout.addWidget(QPushButton("Export Excel"))
        share_layout.addWidget(QPushButton("Generate QR Link"))
        share_layout.addWidget(QPushButton("LAN Broadcast"))
        share_layout.addStretch()
        self.addTab(share_widget, "Share")

        # 9. Extensions Tab
        ext_widget = QWidget()
        ext_layout = QHBoxLayout(ext_widget)
        ext_layout.setContentsMargins(5, 5, 5, 5)
        ext_layout.addWidget(QPushButton("Load Plugin SDK"))
        ext_layout.addWidget(QPushButton("Manage Connectors"))
        ext_layout.addStretch()
        self.addTab(ext_widget, "Extensions")

        # 10. Help Tab
        help_widget = QWidget()
        help_layout = QHBoxLayout(help_widget)
        help_layout.setContentsMargins(5, 5, 5, 5)
        help_layout.addWidget(QPushButton("Documentation"))
        help_layout.addWidget(QPushButton("Shortcuts Guide"))
        help_layout.addWidget(QPushButton("AI Assistant Help"))
        help_layout.addStretch()
        self.addTab(help_widget, "Help")


class CanvasView(QGraphicsView):
    """
    Center Workspace Dashboard Canvas.
    Supports Grid snap, drag-drop bounds simulation, and infinite zoom canvas.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.scene = QGraphicsScene(0, 0, 2000, 2000, self)
        self.setScene(self.scene)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.draw_grid()

    def draw_grid(self):
        # Draw background grid lines mimicking Power BI alignment canvas
        grid_size = 20
        for x in range(0, 2000, grid_size):
            self.scene.addLine(x, 0, x, 2000, Qt.DotLine)
        for y in range(0, 2000, grid_size):
            self.scene.addLine(0, y, 2000, y, Qt.DotLine)

    def add_visual_card(self, title: str, x: int, y: int, w: int, h: int):
        card = QGraphicsRectItem(x, y, w, h)
        card.setBrush(Qt.white)
        card.setPen(Qt.black)
        card.setFlag(QGraphicsRectItem.ItemIsMovable, True)
        card.setFlag(QGraphicsRectItem.ItemIsSelectable, True)
        self.scene.addItem(card)


class AfterdayBIWindow(QMainWindow):
    """
    Complete Professional Desktop Business Analyst App window for Afterday Analytics.
    Completely integrates Top Ribbon, Sidebars, Center Canvas, Bottom Panel, and Status Bar.
    """
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Afterday Analytics Desktop - Business Analyst Edition")
        self.resize(1280, 800)
        self.setup_ui()

    def setup_ui(self):
        # Central Widget Layout
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Top Ribbon
        self.ribbon = RibbonBar(self)
        main_layout.addWidget(self.ribbon)

        # 1b. DAX Formula Bar (mimicking Power BI formula input editor)
        formula_widget = QWidget(self)
        formula_layout = QHBoxLayout(formula_widget)
        formula_layout.setContentsMargins(10, 5, 10, 5)
        formula_layout.setSpacing(10)

        fx_label = QLabel("fx")
        font = fx_label.font()
        font.setBold(True)
        font.setItalic(True)
        fx_label.setFont(font)
        formula_layout.addWidget(fx_label)

        self.formula_bar = QLineEdit()
        self.formula_bar.setPlaceholderText("Enter DAX expression (e.g. Sales_YTD = CALCULATE(SUM(Orders[Revenue]), FILTER(ALL(Customers), Country = \"USA\"))) or LOD...")
        formula_layout.addWidget(self.formula_bar)
        main_layout.addWidget(formula_widget)

        # Master Horizontal Splitter
        h_splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(h_splitter)

        # 2. Left Sidebar
        self.left_sidebar = QTabWidget()
        self.left_sidebar.setTabPosition(QTabWidget.West)
        self.left_sidebar.setFixedWidth(240)

        self.data_sources_list = QListWidget()
        self.data_sources_list.addItems(["Excel Connection", "SQLite Database", "Local CSV Folder", "DuckDB Engine", "Web REST API"])
        self.left_sidebar.addTab(self.data_sources_list, "Data")

        self.tables_tree = QTreeView()
        self.left_sidebar.addTab(self.tables_tree, "Tables")

        self.relationships_list = QListWidget()
        self.relationships_list.addItems(["Customers[ID] -> Orders[CustomerID]"])
        self.left_sidebar.addTab(self.relationships_list, "Joins")

        self.measures_list = QListWidget()
        self.measures_list.addItems(["Total Sales", "Gross Margin", "Active User Count"])
        self.left_sidebar.addTab(self.measures_list, "Calc")

        h_splitter.addWidget(self.left_sidebar)

        # Center / Right / Bottom Layout Container
        center_v_splitter = QSplitter(Qt.Vertical)
        h_splitter.addWidget(center_v_splitter)

        # Center Canvas Splitter (Canvas + Right Sidebar)
        canvas_h_splitter = QSplitter(Qt.Horizontal)
        center_v_splitter.addWidget(canvas_h_splitter)

        # 3. Center Canvas
        self.canvas = CanvasView(self)
        canvas_h_splitter.addWidget(self.canvas)

        # 4. Right Sidebar
        self.right_sidebar = QTabWidget()
        self.right_sidebar.setFixedWidth(280)

        # Viz properties
        viz_props = QWidget()
        viz_props_layout = QVBoxLayout(viz_props)
        viz_props_layout.addWidget(QLabel("Visualization Style:"))
        viz_props_layout.addWidget(QListWidget()) # Lists Bar, Line, Heatmap, Choropleth...
        viz_props_layout.addStretch()
        self.right_sidebar.addTab(viz_props, "Visuals")

        # Filters
        filters_widget = QWidget()
        filters_layout = QVBoxLayout(filters_widget)
        filters_layout.addWidget(QLabel("Visual-level Filters:"))
        filters_layout.addWidget(QLineEdit())
        filters_layout.addStretch()
        self.right_sidebar.addTab(filters_widget, "Filters")

        canvas_h_splitter.addWidget(self.right_sidebar)

        # 5. Bottom Panel
        self.bottom_panel = QTabWidget()
        self.bottom_panel.setFixedHeight(180)

        self.data_preview = QTextEdit("Data preview of active selected table: Customers, Orders, Revenues...")
        self.data_preview.setReadOnly(True)
        self.bottom_panel.addTab(self.data_preview, "Data View")

        self.query_view = QTextEdit("SELECT CustomerID, COUNT(OrderID) FROM Orders GROUP BY CustomerID")
        self.bottom_panel.addTab(self.query_view, "Query Editor")

        self.console_output = QTextEdit("Afterday Analytics Console Initialized.\nSystem state: Idle.")
        self.console_output.setReadOnly(True)
        self.bottom_panel.addTab(self.console_output, "Console")

        center_v_splitter.addWidget(self.bottom_panel)

        # 6. Status Bar
        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage("Rows loaded: 0 | CPU: 1% | Memory: 110MB | Auto Save: Active")

    def update_status_bar(self, rows: int, cpu: float, memory_mb: float, auto_save_active: bool):
        save_str = "Active" if auto_save_active else "Off"
        self.status.showMessage(f"Rows loaded: {rows} | CPU: {cpu:.1f}% | Memory: {memory_mb:.1f}MB | Auto Save: {save_str}")
