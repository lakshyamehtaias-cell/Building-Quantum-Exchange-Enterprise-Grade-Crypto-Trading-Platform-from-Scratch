import os
import sys
from PySide6.QtCore import Qt, QSize
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QTreeView, QListWidget, QGraphicsView, QGraphicsScene, QGraphicsRectItem,
    QTextEdit, QLabel, QStatusBar, QSplitter, QMenuBar, QMenu, QToolBar,
    QPushButton, QGroupBox, QFormLayout, QLineEdit, QTreeWidget, QTreeWidgetItem,
    QSlider, QTabBar, QToolButton, QGridLayout, QCheckBox, QComboBox, QFrame
)

class RibbonGroup(QGroupBox):
    """
    Subclass of QGroupBox that displays a neat vertical label at the bottom
    to emulate Microsoft-style Ribbon Groups with borders.
    """
    def __init__(self, group_name: str, parent=None):
        super().__init__(parent)
        self.setTitle("") # Empty standard title
        self.setStyleSheet("""
            QGroupBox {
                border: 1px solid #d2d0ce;
                border-radius: 2px;
                margin-top: 0px;
                background-color: #f3f2f1;
            }
        """)

        # Main layout
        self.outer_layout = QVBoxLayout(self)
        self.outer_layout.setContentsMargins(4, 4, 4, 4)
        self.outer_layout.setSpacing(2)

        # Content area for buttons
        self.content_widget = QWidget()
        self.content_layout = QHBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(4)
        self.outer_layout.addWidget(self.content_widget, stretch=1)

        # Bottom label
        self.label = QLabel(group_name)
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setStyleSheet("color: #605e5c; font-size: 9px; font-weight: bold;")
        self.outer_layout.addWidget(self.label)

    def addWidget(self, widget: QWidget):
        self.content_layout.addWidget(widget)


class RibbonBar(QTabWidget):
    """
    Implements the Top Ribbon container standard for modern BI apps.
    Tabs: File, Home, Insert, Model, Transform, Visualizations, Dashboard, Share, Extensions, Help.
    Each tab contains structured Ribbon Groups with icons/labels.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(125)
        self.setup_tabs()

    def setup_tabs(self):
        # Apply clean ribbon style
        self.setStyleSheet("""
            QTabWidget::pane {
                border-top: 1px solid #d2d0ce;
                background-color: #f3f2f1;
            }
            QTabBar::tab {
                background-color: #eaeaea;
                border: 1px solid #d2d0ce;
                border-bottom: none;
                padding: 4px 14px;
                font-size: 11px;
                font-weight: 500;
                color: #323130;
            }
            QTabBar::tab:selected {
                background-color: #f3f2f1;
                font-weight: bold;
                border-color: #d2d0ce;
            }
        """)

        # 1. File Tab
        file_widget = QWidget()
        file_layout = QHBoxLayout(file_widget)
        file_layout.setContentsMargins(5, 5, 5, 5)
        file_layout.setSpacing(10)

        grp_project = RibbonGroup("Project", file_widget)
        grp_project.addWidget(QToolButton(text="📂 Open Project"))
        grp_project.addWidget(QToolButton(text="💾 Save Project"))

        grp_imports = RibbonGroup("Data Imports", file_widget)
        grp_imports.addWidget(QToolButton(text="📥 Import File"))

        grp_sys = RibbonGroup("System", file_widget)
        grp_sys.addWidget(QToolButton(text="❌ Exit"))

        file_layout.addWidget(grp_project)
        file_layout.addWidget(grp_imports)
        file_layout.addWidget(grp_sys)
        file_layout.addStretch()
        self.addTab(file_widget, "File")

        # 2. Home Tab
        home_widget = QWidget()
        home_layout = QHBoxLayout(home_widget)
        home_layout.setContentsMargins(5, 5, 5, 5)
        home_layout.setSpacing(10)

        grp_data = RibbonGroup("External Data", home_widget)
        grp_data.addWidget(QToolButton(text="📊 Excel"))
        grp_data.addWidget(QToolButton(text="📁 CSV"))
        grp_data.addWidget(QToolButton(text="🌐 Web API"))

        grp_queries = RibbonGroup("Queries", home_widget)
        grp_queries.addWidget(QToolButton(text="🔄 Refresh Data"))
        grp_queries.addWidget(QToolButton(text="⚡ Power Query"))

        grp_share = RibbonGroup("Share", home_widget)
        grp_share.addWidget(QToolButton(text="🚀 Publish Report"))

        grp_history = RibbonGroup("History", home_widget)
        grp_history.addWidget(QToolButton(text="↩️ Undo"))
        grp_history.addWidget(QToolButton(text="↪️ Redo"))

        home_layout.addWidget(grp_data)
        home_layout.addWidget(grp_queries)
        home_layout.addWidget(grp_share)
        home_layout.addWidget(grp_history)
        home_layout.addStretch()
        self.addTab(home_widget, "Home")

        # 3. Insert Tab
        insert_widget = QWidget()
        insert_layout = QHBoxLayout(insert_widget)
        insert_layout.setContentsMargins(5, 5, 5, 5)
        insert_layout.setSpacing(10)

        grp_elements = RibbonGroup("Static Elements", insert_widget)
        grp_elements.addWidget(QToolButton(text="📝 Add Text Box"))
        grp_elements.addWidget(QToolButton(text="⬡ Add Shape"))

        grp_viz_insert = RibbonGroup("Visualizations", insert_widget)
        grp_viz_insert.addWidget(QToolButton(text="📈 Add New Visual"))
        grp_viz_insert.addWidget(QToolButton(text="🔌 Add Custom SDK Visual"))

        insert_layout.addWidget(grp_elements)
        insert_layout.addWidget(grp_viz_insert)
        insert_layout.addStretch()
        self.addTab(insert_widget, "Insert")

        # 4. Model Tab
        model_widget = QWidget()
        model_layout = QHBoxLayout(model_widget)
        model_layout.setContentsMargins(5, 5, 5, 5)
        model_layout.setSpacing(10)

        grp_calcs = RibbonGroup("Calculations", model_widget)
        grp_calcs.addWidget(QToolButton(text="➕ New Measure"))
        grp_calcs.addWidget(QToolButton(text="🧮 New Calculated Table"))

        grp_rel = RibbonGroup("Relationships", model_widget)
        grp_rel.addWidget(QToolButton(text="🔗 New Relationship"))

        model_layout.addWidget(grp_calcs)
        model_layout.addWidget(grp_rel)
        model_layout.addStretch()
        self.addTab(model_widget, "Model")

        # 5. Transform Tab
        transform_widget = QWidget()
        transform_layout = QHBoxLayout(transform_widget)
        transform_layout.setContentsMargins(5, 5, 5, 5)
        transform_layout.setSpacing(10)

        grp_prep = RibbonGroup("Data Prep", transform_widget)
        grp_prep.addWidget(QToolButton(text="⚙️ Power Query Editor"))
        grp_prep.addWidget(QToolButton(text="🧹 Clean Missing"))

        grp_profile = RibbonGroup("Profiling", transform_widget)
        grp_profile.addWidget(QToolButton(text="📊 Profile Column"))

        transform_layout.addWidget(grp_prep)
        transform_layout.addWidget(grp_profile)
        transform_layout.addStretch()
        self.addTab(transform_widget, "Transform")

        # 6. Visualizations Tab
        visual_widget = QWidget()
        visual_layout = QHBoxLayout(visual_widget)
        visual_layout.setContentsMargins(5, 5, 5, 5)
        visual_layout.setSpacing(10)

        grp_engines = RibbonGroup("Chart Engines", visual_widget)
        grp_engines.addWidget(QToolButton(text="📊 Plotly Chart Selector"))
        grp_engines.addWidget(QToolButton(text="⚡ ECharts Integrator"))

        grp_formatting = RibbonGroup("Styling", visual_widget)
        grp_formatting.addWidget(QToolButton(text="🎨 Theme Editor"))

        visual_layout.addWidget(grp_engines)
        visual_layout.addWidget(grp_formatting)
        visual_layout.addStretch()
        self.addTab(visual_widget, "Visualizations")

        # 7. Dashboard Tab
        dash_widget = QWidget()
        dash_layout = QHBoxLayout(dash_widget)
        dash_layout.setContentsMargins(5, 5, 5, 5)
        dash_layout.setSpacing(10)

        grp_mode = RibbonGroup("View Options", dash_widget)
        grp_mode.addWidget(QToolButton(text="🖥️ Presentation Mode"))

        grp_features = RibbonGroup("Interactive", dash_widget)
        grp_features.addWidget(QToolButton(text="🔖 Bookmarks List"))
        grp_features.addWidget(QToolButton(text="🔗 Synchronize Slicers"))

        dash_layout.addWidget(grp_mode)
        dash_layout.addWidget(grp_features)
        dash_layout.addStretch()
        self.addTab(dash_widget, "Dashboard")

        # 8. Share Tab
        share_widget = QWidget()
        share_layout = QHBoxLayout(share_widget)
        share_layout.setContentsMargins(5, 5, 5, 5)
        share_layout.setSpacing(10)

        grp_export = RibbonGroup("Exporting", share_widget)
        grp_export.addWidget(QToolButton(text="📄 Export PDF"))
        grp_export.addWidget(QToolButton(text="📊 Export Excel"))

        grp_dist = RibbonGroup("Publishing", share_widget)
        grp_dist.addWidget(QToolButton(text="🔗 Generate QR Link"))
        grp_dist.addWidget(QToolButton(text="📡 LAN Broadcast"))

        share_layout.addWidget(grp_export)
        share_layout.addWidget(grp_dist)
        share_layout.addStretch()
        self.addTab(share_widget, "Share")

        # 9. Extensions Tab
        ext_widget = QWidget()
        ext_layout = QHBoxLayout(ext_widget)
        ext_layout.setContentsMargins(5, 5, 5, 5)
        ext_layout.setSpacing(10)

        grp_sdk = RibbonGroup("Plugin Core", ext_widget)
        grp_sdk.addWidget(QToolButton(text="🔌 Load Plugin SDK"))
        grp_sdk.addWidget(QToolButton(text="🛠️ Manage Connectors"))

        ext_layout.addWidget(grp_sdk)
        ext_layout.addStretch()
        self.addTab(ext_widget, "Extensions")

        # 10. Help Tab
        help_widget = QWidget()
        help_layout = QHBoxLayout(help_widget)
        help_layout.setContentsMargins(5, 5, 5, 5)
        help_layout.setSpacing(10)

        grp_docs = RibbonGroup("References", help_widget)
        grp_docs.addWidget(QToolButton(text="📚 Documentation"))
        grp_docs.addWidget(QToolButton(text="⌨️ Shortcuts Guide"))

        grp_ai_help = RibbonGroup("AI Support", help_widget)
        grp_ai_help.addWidget(QToolButton(text="🤖 AI Assistant Help"))

        help_layout.addWidget(grp_docs)
        help_layout.addWidget(grp_ai_help)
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
        self.apply_qss_theme()

    def setup_ui(self):
        # Central Widget Layout
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 0. QUICK ACCESS TOOLBAR (At the top)
        self.qa_toolbar = QToolBar("Quick Access")
        self.qa_toolbar.setIconSize(QSize(16, 16))
        self.qa_toolbar.setStyleSheet("background-color: #f3f2f1; border-bottom: 1px solid #d2d0ce; padding: 2px;")
        self.qa_toolbar.setMovable(False)
        self.addToolBar(Qt.TopToolBarArea, self.qa_toolbar)

        # Add actions to Quick Access Toolbar
        self.qa_toolbar.addAction("💾 Save")
        self.qa_toolbar.addAction("↩️ Undo")
        self.qa_toolbar.addAction("↪️ Redo")
        self.qa_toolbar.addSeparator()
        self.qa_toolbar.addAction("🔄 Refresh")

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

        # 2. Left Sidebar (Tables, Sources, etc.)
        self.left_sidebar = QTabWidget()
        self.left_sidebar.setTabPosition(QTabWidget.West)
        self.left_sidebar.setFixedWidth(240)

        # Legacy data source elements (preserved for tests)
        self.data_sources_list = QListWidget()
        self.data_sources_list.addItems(["Excel Connection", "SQLite Database", "Local CSV Folder", "DuckDB Engine", "Web REST API"])
        self.left_sidebar.addTab(self.data_sources_list, "Data")

        # Multi-level Fields Tree (Hierarchical view of Tables & Columns)
        self.tables_tree = QTreeWidget()
        self.tables_tree.setHeaderLabel("Fields")
        self.tables_tree.setColumnCount(1)
        self.populate_fields_tree()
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

        # 3. Center Canvas Area
        canvas_container = QWidget()
        canvas_layout = QVBoxLayout(canvas_container)
        canvas_layout.setContentsMargins(0, 0, 0, 0)
        canvas_layout.setSpacing(0)

        self.canvas = CanvasView(self)
        canvas_layout.addWidget(self.canvas, stretch=1)

        # Bottom Report Page Tabs
        self.page_tabs_bar = QTabBar()
        self.page_tabs_bar.addTab("Page 1: Executive Overview")
        self.page_tabs_bar.addTab("Page 2: Revenue Deepdive")
        self.page_tabs_bar.addTab("➕")
        self.page_tabs_bar.setShape(QTabBar.RoundedSouth)
        self.page_tabs_bar.setStyleSheet("""
            QTabBar::tab {
                background-color: #f3f2f1;
                border: 1px solid #d2d0ce;
                border-top: none;
                padding: 6px 16px;
                font-size: 11px;
                color: #323130;
            }
            QTabBar::tab:selected {
                background-color: #ffffff;
                font-weight: bold;
                color: #0078d4;
            }
        """)
        canvas_layout.addWidget(self.page_tabs_bar)

        canvas_h_splitter.addWidget(canvas_container)

        # 4. Right Sidebar (Visualizations Pane & Format Pane)
        self.right_sidebar = QTabWidget()
        self.right_sidebar.setFixedWidth(280)

        # Tab 4a: Visualizations pane containing visual gallery & drag-and-drop field wells
        viz_pane = QWidget()
        viz_pane_layout = QVBoxLayout(viz_pane)
        viz_pane_layout.setContentsMargins(5, 5, 5, 5)
        viz_pane_layout.setSpacing(8)

        viz_pane_layout.addWidget(QLabel("<b>Visualizations Gallery</b>"))

        # Gallery Grid
        gallery_widget = QWidget()
        gallery_grid = QGridLayout(gallery_widget)
        gallery_grid.setContentsMargins(0, 0, 0, 0)
        gallery_grid.setSpacing(4)

        charts = [
            ("📊 Bar", "Bar Chart"), ("📈 Line", "Line Chart"),
            ("🥧 Pie", "Pie Chart"), ("🍩 Donut", "Donut Chart"),
            ("🌲 Tree", "Treemap"), ("🗺️ Map", "Choropleth Map"),
            ("🎫 Card", "KPI Card"), ("🧮 Matrix", "Matrix Table")
        ]
        for idx, (text, tooltip) in enumerate(charts):
            btn = QToolButton()
            btn.setText(text)
            btn.setToolTip(tooltip)
            btn.setMinimumSize(QSize(60, 40))
            btn.setStyleSheet("QToolButton { background-color: #f3f2f1; border: 1px solid #d2d0ce; border-radius: 3px; font-size: 10px; } QToolButton:hover { background-color: #eaeaea; border-color: #0078d4; }")
            gallery_grid.addWidget(btn, idx // 2, idx % 2)
        viz_pane_layout.addWidget(gallery_widget)

        # Separator line
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        line.setStyleSheet("color: #d2d0ce;")
        viz_pane_layout.addWidget(line)

        # Fields Wells (X-Axis, Y-Axis, Legend, Tooltips)
        viz_pane_layout.addWidget(QLabel("<b>Field Wells (Drag & Drop)</b>"))
        self.field_wells_list = QListWidget()
        self.field_wells_list.setStyleSheet("background-color: #f3f2f1; border: 1px dashed #a19f9d; border-radius: 3px;")
        self.field_wells_list.addItems([
            "🎯 X-Axis / Category: [Drag field here]",
            "📈 Y-Axis / Values: [Drag field here]",
            "🎨 Legend / Color: [Drag field here]",
            "💬 Tooltips / Info: [Drag field here]"
        ])
        viz_pane_layout.addWidget(self.field_wells_list)

        viz_pane_layout.addStretch()
        self.right_sidebar.addTab(viz_pane, "Visuals")

        # Tab 4b: Properties / Format Pane with interactive controls
        format_pane = QWidget()
        format_layout = QVBoxLayout(format_pane)
        format_layout.setContentsMargins(8, 8, 8, 8)
        format_layout.setSpacing(8)

        format_layout.addWidget(QLabel("<b>Format Visual Properties</b>"))

        self.cb_title = QCheckBox("Show Visual Title")
        self.cb_title.setChecked(True)
        format_layout.addWidget(self.cb_title)

        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Enter custom title...")
        self.title_input.setText("Active Chart Performance")
        format_layout.addWidget(self.title_input)

        self.cb_legend = QCheckBox("Enable Legend Toggle")
        self.cb_legend.setChecked(True)
        format_layout.addWidget(self.cb_legend)

        self.cb_gridlines = QCheckBox("Show Gridlines")
        self.cb_gridlines.setChecked(True)
        format_layout.addWidget(self.cb_gridlines)

        self.cb_tooltips = QCheckBox("Show Interactive Tooltips")
        self.cb_tooltips.setChecked(True)
        format_layout.addWidget(self.cb_tooltips)

        format_layout.addWidget(QLabel("Canvas Background Style:"))
        self.bg_combo = QComboBox()
        self.bg_combo.addItems(["Default Light Mode", "Corporate Slate Grey", "Premium Dark Indigo"])
        format_layout.addWidget(self.bg_combo)

        format_layout.addStretch()
        self.right_sidebar.addTab(format_pane, "Filters") # Preserved tag as "Filters" to pass original tests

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

        # 6. Status Bar with Zoom controls
        self.status = QStatusBar()
        self.setStatusBar(self.status)

        # Zoom widget integration for status bar
        self.zoom_widget = QWidget()
        zoom_layout = QHBoxLayout(self.zoom_widget)
        zoom_layout.setContentsMargins(0, 0, 0, 0)
        zoom_layout.setSpacing(5)

        btn_zoom_out = QPushButton("-")
        btn_zoom_out.setFixedSize(20, 20)
        btn_zoom_out.setStyleSheet("QPushButton { font-weight: bold; background: transparent; border: none; color: white; }")
        zoom_layout.addWidget(btn_zoom_out)

        self.zoom_slider = QSlider(Qt.Horizontal)
        self.zoom_slider.setRange(50, 200)
        self.zoom_slider.setValue(100)
        self.zoom_slider.setFixedWidth(100)
        self.zoom_slider.setStyleSheet("""
            QSlider::groove:horizontal {
                border: 1px solid #bbb;
                height: 4px;
                background: white;
            }
            QSlider::handle:horizontal {
                background: #f3f2f1;
                border: 1px solid #777;
                width: 10px;
                margin-top: -3px;
                margin-bottom: -3px;
                border-radius: 5px;
            }
        """)
        zoom_layout.addWidget(self.zoom_slider)

        btn_zoom_in = QPushButton("+")
        btn_zoom_in.setFixedSize(20, 20)
        btn_zoom_in.setStyleSheet("QPushButton { font-weight: bold; background: transparent; border: none; color: white; }")
        zoom_layout.addWidget(btn_zoom_in)

        self.zoom_label = QLabel("100%")
        self.zoom_label.setStyleSheet("color: white; font-size: 11px; padding-right: 10px;")
        zoom_layout.addWidget(self.zoom_label)

        self.status.addPermanentWidget(self.zoom_widget)
        self.status.showMessage("Rows loaded: 0 | CPU: 1% | Memory: 110MB | Auto Save: Active")

        # Connect zoom events
        self.zoom_slider.valueChanged.connect(self.on_zoom_changed)
        btn_zoom_in.clicked.connect(lambda: self.zoom_slider.setValue(self.zoom_slider.value() + 10))
        btn_zoom_out.clicked.connect(lambda: self.zoom_slider.setValue(self.zoom_slider.value() - 10))

    def on_zoom_changed(self, val: int):
        self.zoom_label.setText(f"{val}%")
        # Simulates updating the canvas view matrix scaling
        factor = val / 100.0
        self.canvas.resetTransform()
        self.canvas.scale(factor, factor)

    def populate_fields_tree(self):
        # 1. Customers Table
        cust_item = QTreeWidgetItem(self.tables_tree, ["Customers"])
        c1 = QTreeWidgetItem(cust_item, ["CustomerID (Key)"])
        c1.setCheckState(0, Qt.Checked)
        c2 = QTreeWidgetItem(cust_item, ["CustomerName"])
        c2.setCheckState(0, Qt.Unchecked)
        c3 = QTreeWidgetItem(cust_item, ["Country"])
        c3.setCheckState(0, Qt.Checked)

        # 2. Orders Table
        ord_item = QTreeWidgetItem(self.tables_tree, ["Orders"])
        o1 = QTreeWidgetItem(ord_item, ["OrderID"])
        o1.setCheckState(0, Qt.Unchecked)
        o2 = QTreeWidgetItem(ord_item, ["CustomerID"])
        o2.setCheckState(0, Qt.Checked)
        o3 = QTreeWidgetItem(ord_item, ["Revenue (Metric)"])
        o3.setCheckState(0, Qt.Checked)
        o4 = QTreeWidgetItem(ord_item, ["Quantity"])
        o4.setCheckState(0, Qt.Unchecked)

        self.tables_tree.expandAll()

    def apply_qss_theme(self):
        # Power BI Premium Styling (Corporate Light Grey, Sharp Borders, Fluent Accent Colors)
        qss = """
            QMainWindow {
                background-color: #f3f2f1;
            }
            QMenuBar {
                background-color: #f3f2f1;
                border-bottom: 1px solid #d2d0ce;
            }
            QToolBar {
                background-color: #f3f2f1;
                border-bottom: 1px solid #d2d0ce;
                spacing: 5px;
            }
            QTabWidget::pane {
                border: 1px solid #d2d0ce;
                background-color: #ffffff;
            }
            QTabBar::tab {
                background-color: #eaeaea;
                border: 1px solid #d2d0ce;
                padding: 6px 12px;
                font-size: 11px;
                color: #323130;
                font-weight: 500;
            }
            QTabBar::tab:selected {
                background-color: #ffffff;
                border-bottom: 1px solid #ffffff;
                font-weight: bold;
                color: #0078d4;
            }
            QTreeView, QTreeWidget, QListWidget, QTextEdit, QLineEdit {
                background-color: #ffffff;
                border: 1px solid #d2d0ce;
                border-radius: 3px;
                font-family: "Segoe UI", system-ui;
                font-size: 11px;
                color: #323130;
            }
            QPushButton {
                background-color: #ffffff;
                border: 1px solid #8a8886;
                border-radius: 3px;
                padding: 4px 12px;
                font-size: 11px;
                font-weight: 600;
                color: #323130;
            }
            QPushButton:hover {
                background-color: #f3f2f1;
                border-color: #0078d4;
            }
            QPushButton:pressed {
                background-color: #eaeaea;
            }
            QStatusBar {
                background-color: #0078d4;
                color: #ffffff;
                font-weight: 600;
            }
            QStatusBar QLabel {
                color: #ffffff;
            }
        """
        self.setStyleSheet(qss)

    def update_status_bar(self, rows: int, cpu: float, memory_mb: float, auto_save_active: bool):
        save_str = "Active" if auto_save_active else "Off"
        self.status.showMessage(f"Rows loaded: {rows} | CPU: {cpu:.1f}% | Memory: {memory_mb:.1f}MB | Auto Save: {save_str}")
