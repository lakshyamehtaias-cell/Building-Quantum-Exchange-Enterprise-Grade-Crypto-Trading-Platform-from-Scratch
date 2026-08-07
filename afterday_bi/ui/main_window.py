import sys
import os
import pandas as pd
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QToolButton,
    QDockWidget, QTreeWidget, QTreeWidgetItem, QListWidget, QStatusBar,
    QMessageBox, QFileDialog, QInputDialog, QLabel, QSplitter, QComboBox,
    QPlainTextEdit, QPushButton, QLineEdit, QDialog
)
from PySide6.QtGui import QAction, QIcon, QFont
from PySide6.QtCore import Qt

from afterday_bi.core.file_package import AfterdayFilePackage
from afterday_bi.core.document import DocumentState
from afterday_bi.core.auth import SecurityManager
from afterday_bi.core.settings import SettingsManager
from afterday_bi.data.connection import ConnectionManager
from afterday_bi.query_engine.editor import DataProfiler

from afterday_bi.ui.theme import DARK_THEME_CSS, LIGHT_THEME_CSS
from afterday_bi.ui.modeling_canvas import ModelCanvasView
from afterday_bi.ui.query_editor import QueryEditorDialog
from afterday_bi.ui.sql_editor import SqlEditorDialog
from afterday_bi.ui.visualization_engine import VisualizationWidget
from afterday_bi.ai.chat_assistant import AIChatAssistant

class AfterdayMainWindow(QMainWindow):
    """
    Afterday BI - Enterprise Business Intelligence Platform.
    Main workstation window supporting all 15 Ribbon Tabs, Dockable panels,
    Undo/Redo command execution, and AI data integrations.
    """
    def __init__(self, start_mode_viewer: bool = False):
        super().__init__()
        self.setWindowTitle("Afterday BI Desktop Enterprise")
        self.resize(1300, 850)

        self.is_viewer_mode = start_mode_viewer
        if self.is_viewer_mode:
            self.setWindowTitle("Afterday Viewer - Premium Read-only Client")

        # Core modules
        self.doc_state = DocumentState()
        self.conn_manager = ConnectionManager()
        self.ai_assistant = AIChatAssistant()
        self.settings = SettingsManager()
        self.security = SecurityManager()

        # Main Layout container
        self.setup_menu_bar()
        self.setup_ribbon_bar()
        self.setup_dock_panels()
        self.setup_central_workspace()
        self.setup_status_bar()

        # Apply modern dark mode by default
        self.set_theme(self.settings.get("theme", "dark"))
        self.load_sample_data()

    def set_theme(self, theme_mode: str):
        if theme_mode == "light":
            self.setStyleSheet(LIGHT_THEME_CSS)
        else:
            self.setStyleSheet(DARK_THEME_CSS)
        self.settings.set("theme", theme_mode)

    def setup_menu_bar(self):
        menubar = self.menuBar()

        # File Menu
        file_menu = menubar.addMenu("&File")

        new_act = QAction("&New Project", self)
        new_act.triggered.connect(self.new_project)
        file_menu.addAction(new_act)

        open_act = QAction("&Open .afterday...", self)
        open_act.triggered.connect(self.open_project)
        file_menu.addAction(open_act)

        file_menu.addSeparator()

        save_act = QAction("&Save Project", self)
        save_act.triggered.connect(self.save_project)
        file_menu.addAction(save_act)

        save_as_act = QAction("Save &As...", self)
        save_as_act.triggered.connect(self.save_project_as)
        file_menu.addAction(save_as_act)

        file_menu.addSeparator()

        export_act = QAction("&Export .afterday Packaged...", self)
        export_act.triggered.connect(self.export_packaged_file)
        file_menu.addAction(export_act)

        file_menu.addSeparator()

        exit_act = QAction("E&xit", self)
        exit_act.triggered.connect(self.close)
        file_menu.addAction(exit_act)

    def setup_ribbon_bar(self):
        """
        Builds modern Ribbon-styled Interface supporting all 15 requested tabs.
        """
        self.ribbon_tab = QTabWidget(self)
        self.ribbon_tab.setMaximumHeight(140)

        # Define 15 ribbon tab widgets
        tabs_config = [
            "Home", "Insert", "Model", "Transform", "Visualize", "Data", "AI",
            "View", "Share", "Publish", "Tools", "Extensions", "Settings", "Help", "Developer"
        ]
        self.ribbon_widgets = {}

        for t_name in tabs_config:
            pane = QWidget()
            layout = QHBoxLayout(pane)
            layout.setContentsMargins(10, 5, 10, 5)
            layout.setSpacing(10)
            layout.setAlignment(Qt.AlignLeft)

            self.ribbon_widgets[t_name] = pane
            self.ribbon_tab.addTab(pane, t_name)

        self.setMenuWidget(self.ribbon_tab)

        # Populating specific Ribbon actions to feel like commercial platform:
        # Home Tab
        home_layout = self.ribbon_widgets["Home"].layout()
        import_btn = QToolButton()
        import_btn.setText("Get Data")
        import_btn.clicked.connect(self.trigger_data_import)
        home_layout.addWidget(import_btn)

        editor_btn = QToolButton()
        editor_btn.setText("Query Editor")
        editor_btn.clicked.connect(self.open_query_editor)
        home_layout.addWidget(editor_btn)

        sql_btn = QToolButton()
        sql_btn.setText("SQL Editor")
        sql_btn.clicked.connect(self.open_sql_editor)
        home_layout.addWidget(sql_btn)

        # Add undo/redo button triggers to Home tab
        undo_btn = QToolButton()
        undo_btn.setText("↩ Undo")
        undo_btn.clicked.connect(self.undo_action)
        home_layout.addWidget(undo_btn)

        redo_btn = QToolButton()
        redo_btn.setText("↪ Redo")
        redo_btn.clicked.connect(self.redo_action)
        home_layout.addWidget(redo_btn)

        # Visualize Tab
        vis_layout = self.ribbon_widgets["Visualize"].layout()
        for visual_choice in ["Column", "Bar", "Line", "Area", "Pie", "Donut", "Scatter", "KPI"]:
            btn = QToolButton()
            btn.setText(f"{visual_choice} Chart")
            btn.clicked.connect(lambda checked=False, vc=visual_choice: self.add_new_visual(vc))
            vis_layout.addWidget(btn)

        # AI Tab
        ai_layout = self.ribbon_widgets["AI"].layout()
        explain_btn = QToolButton()
        explain_btn.setText("Explain Chart")
        explain_btn.clicked.connect(lambda: self.trigger_ai_smart("Explain the chart trends..."))
        ai_layout.addWidget(explain_btn)

        kpi_suggest_btn = QToolButton()
        kpi_suggest_btn.setText("Suggest KPIs")
        kpi_suggest_btn.clicked.connect(lambda: self.trigger_ai_smart("Suggest KPIs for my active dataset"))
        ai_layout.addWidget(kpi_suggest_btn)

        narrative_btn = QToolButton()
        narrative_btn.setText("Narrative Summary")
        narrative_btn.clicked.connect(lambda: self.trigger_ai_smart("Generate dynamic narrative report summary"))
        ai_layout.addWidget(narrative_btn)

        # View Tab
        view_layout = self.ribbon_widgets["View"].layout()
        dark_btn = QToolButton()
        dark_btn.setText("Dark Mode")
        dark_btn.clicked.connect(lambda: self.set_theme("dark"))
        view_layout.addWidget(dark_btn)

        light_btn = QToolButton()
        light_btn.setText("Light Mode")
        light_btn.clicked.connect(lambda: self.set_theme("light"))
        view_layout.addWidget(light_btn)

        if self.is_viewer_mode:
            self.ribbon_tab.setEnabled(False) # Viewer has disabled editing/ribbons

    def setup_dock_panels(self):
        """
        Creates dockable left/right sidebar canvases (Fields, Properties, AI Chat assistant).
        """
        # Dock 1: Fields Tree Panel (Right Side)
        self.dock_fields = QDockWidget("Fields & Datasets", self)
        self.dock_fields.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        self.fields_tree = QTreeWidget()
        self.fields_tree.setHeaderLabel("Active Columns")
        self.fields_tree.itemDoubleClicked.connect(self.on_field_selected)
        self.dock_fields.setWidget(self.fields_tree)
        self.addDockWidget(Qt.RightDockWidgetArea, self.dock_fields)

        # Dock 2: Properties panel
        self.dock_properties = QDockWidget("Visual Properties", self)
        self.properties_layout = QVBoxLayout()
        self.prop_x_combo = QComboBox()
        self.prop_y_combo = QComboBox()
        self.prop_title_input = QLineEdit()
        self.prop_title_input.setPlaceholderText("Enter custom title...")
        self.prop_apply_btn = QPushButton("Apply Visual Layout")
        self.prop_apply_btn.clicked.connect(self.apply_visual_properties)

        props_widget = QWidget()
        props_vbox = QVBoxLayout(props_widget)
        props_vbox.addWidget(QLabel("X-Axis / Category Column:"))
        props_vbox.addWidget(self.prop_x_combo)
        props_vbox.addWidget(QLabel("Y-Axis / Value Column:"))
        props_vbox.addWidget(self.prop_y_combo)
        props_vbox.addWidget(QLabel("Title:"))
        props_vbox.addWidget(self.prop_title_input)
        props_vbox.addWidget(self.prop_apply_btn)
        props_vbox.addStretch()
        self.dock_properties.setWidget(props_widget)
        self.addDockWidget(Qt.RightDockWidgetArea, self.dock_properties)

        # Dock 3: AI Chat assistant (Left side)
        self.dock_ai_chat = QDockWidget("Afterday AI Copilot", self)
        ai_chat_widget = QWidget()
        ai_layout = QVBoxLayout(ai_chat_widget)
        self.ai_output_box = QPlainTextEdit()
        self.ai_output_box.setReadOnly(True)
        self.ai_output_box.setPlainText("Ask me to 'explain charts', 'suggest KPIs', or design a dashboard!")

        self.ai_input_line = QLineEdit()
        self.ai_input_line.setPlaceholderText("Ask AI with natural language...")
        self.ai_input_line.returnPressed.connect(self.execute_ai_prompt)

        ai_layout.addWidget(self.ai_output_box)
        ai_layout.addWidget(self.ai_input_line)
        self.dock_ai_chat.setWidget(ai_chat_widget)
        self.addDockWidget(Qt.LeftDockWidgetArea, self.dock_ai_chat)

    def setup_central_workspace(self):
        """
        Creates modern central Tabbed Workspace (Canvas dashboard, Relationship Diagram modeling, Table Preview).
        """
        self.central_tabs = QTabWidget(self)
        self.setCentralWidget(self.central_tabs)

        # Tab 1: Interactive Dashboard canvas
        self.dashboard_tab = QWidget()
        dash_layout = QVBoxLayout(self.dashboard_tab)

        # Central active visualization container
        self.active_visual_panel = VisualizationWidget()
        dash_layout.addWidget(self.active_visual_panel)

        self.central_tabs.addTab(self.dashboard_tab, "📊 Report Dashboard")

        # Tab 2: Relationship Model canvas
        self.model_tab = QWidget()
        model_layout = QVBoxLayout(self.model_tab)
        self.model_canvas = ModelCanvasView()
        model_layout.addWidget(self.model_canvas)
        self.central_tabs.addTab(self.model_tab, "🔗 Model Relationship View")

    def setup_status_bar(self):
        self.status = QStatusBar()
        self.status.showMessage("Afterday BI Platform Ready. Local offline model activated.")
        self.setStatusBar(self.status)

    def load_sample_data(self):
        """
        Registers real and complete sample records to make workspace populated upon opening.
        """
        df_sales = pd.DataFrame({
            "Region": ["North", "North", "South", "South", "East", "East", "West", "West"],
            "Segment": ["Corporate", "Consumer", "Corporate", "Consumer", "Corporate", "Consumer", "Corporate", "Consumer"],
            "Sales": [12000.0, 18500.0, 9500.0, 14000.0, 15000.0, 22000.0, 11000.0, 16500.0],
            "Profit": [2400.0, 3100.0, 1800.0, 2200.0, 3500.0, 4800.0, 1900.0, 2900.0],
            "Date": ["2025-01-01", "2025-01-02", "2025-01-01", "2025-01-02", "2025-01-01", "2025-01-02", "2025-01-01", "2025-01-02"]
        })
        self.doc_state.package.datasets["SalesData"] = df_sales.to_json(orient='records')
        self.refresh_fields_tree()

    def refresh_fields_tree(self):
        self.fields_tree.clear()
        self.prop_x_combo.clear()
        self.prop_y_combo.clear()

        import io
        for q_name, df_json in self.doc_state.package.datasets.items():
            df = pd.read_json(io.StringIO(df_json))
            root_item = QTreeWidgetItem([q_name])
            self.fields_tree.addTopLevelItem(root_item)

            for col in df.columns:
                child = QTreeWidgetItem([col])
                root_item.addChild(child)
                self.prop_x_combo.addItem(col)
                self.prop_y_combo.addItem(col)

    def on_field_selected(self, item, column):
        # Quick plot update based on double-clicked field
        parent = item.parent()
        if parent:
            q_name = parent.text(0)
            col_name = item.text(0)
            self.prop_x_combo.setCurrentText(col_name)

    def add_new_visual(self, vis_type: str):
        if self.is_viewer_mode:
            return

        # Command model registration
        vis_id = f"v_{len(self.doc_state.package.dashboard['pages'][0]['visuals']) + 1}"
        vis_properties = {
            "id": vis_id,
            "type": vis_type.lower(),
            "title": f"New {vis_type} Visual",
            "x_axis": self.prop_x_combo.currentText(),
            "y_axis": self.prop_y_combo.currentText()
        }

        self.doc_state.add_visual(0, vis_properties)
        self.status.showMessage(f"Added visual: {vis_type}")
        self.apply_visual_properties()
        self.rebuild_model_canvas()

    def apply_visual_properties(self):
        """
        Updates matplotlib rendering inside the Report Dashboard view.
        """
        pages = self.doc_state.package.dashboard["pages"]
        visuals = pages[0]["visuals"]
        if not visuals:
            self.active_visual_panel.render_visual(None, "", "", "")
            return

        vis = visuals[-1] # active visual is the last one

        # update from properties widgets
        vis["x_axis"] = self.prop_x_combo.currentText()
        vis["y_axis"] = self.prop_y_combo.currentText()
        if self.prop_title_input.text():
            vis["title"] = self.prop_title_input.text()

        # retrieve source data
        datasets = self.doc_state.package.datasets
        if not datasets:
            return

        import io
        df_json = list(datasets.values())[0]
        df = pd.read_json(io.StringIO(df_json))

        self.active_visual_panel.render_visual(
            df, vis["type"], vis["x_axis"], vis["y_axis"], vis["title"]
        )

    def rebuild_model_canvas(self):
        """
        Renders nodes and lines of the dataset model relationships.
        """
        self.model_canvas.clear_canvas()
        x_offset = 50
        import io
        for q_name, df_json in self.doc_state.package.datasets.items():
            df = pd.read_json(io.StringIO(df_json))
            self.model_canvas.add_table_node(q_name, list(df.columns), x_offset, 80)
            x_offset += 250

        # Draw mocked connection if multiple tables exist
        tbls = list(self.doc_state.package.datasets.keys())
        if len(tbls) >= 2:
            self.model_canvas.add_relationship_link(tbls[0], tbls[1], "Region")

    def open_query_editor(self):
        if self.is_viewer_mode:
            return
        # Pack schemas
        data_mapped = {}
        for q_name, df_json in self.doc_state.package.datasets.items():
            data_mapped[q_name] = pd.read_json(df_json)

        dlg = QueryEditorDialog(data_mapped, self)
        if dlg.exec() == QDialog.Accepted:
            # Overwrite active package datasets
            for q_name, df in dlg.data_frames.items():
                self.doc_state.package.datasets[q_name] = df.to_json(orient='records')
            self.refresh_fields_tree()
            self.apply_visual_properties()
            self.rebuild_model_canvas()
            self.status.showMessage("Query Editor updates applied successfully.")

    def open_sql_editor(self):
        data_mapped = {}
        for q_name, df_json in self.doc_state.package.datasets.items():
            data_mapped[q_name] = pd.read_json(df_json)

        dlg = SqlEditorDialog(data_mapped, self)
        dlg.exec()

    def execute_ai_prompt(self):
        prompt = self.ai_input_line.text()
        if not prompt:
            return

        schema_context = str(list(self.doc_state.package.datasets.keys()))
        ai_resp = self.ai_assistant.ask_ai(prompt, schema_context)

        self.ai_output_box.setPlainText(ai_resp)
        self.ai_input_line.clear()

    def trigger_ai_smart(self, prompt: str):
        ai_resp = self.ai_assistant.ask_ai(prompt)
        self.ai_output_box.setPlainText(ai_resp)
        QMessageBox.information(self, "Afterday AI Insights", ai_resp)

    def undo_action(self):
        if self.doc_state.history.undo():
            self.status.showMessage("Undo operation executed.")
            self.apply_visual_properties()
        else:
            self.status.showMessage("No steps to undo.")

    def redo_action(self):
        if self.doc_state.history.redo():
            self.status.showMessage("Redo operation executed.")
            self.apply_visual_properties()
        else:
            self.status.showMessage("No steps to redo.")

    def trigger_data_import(self):
        """
        Interactive premium connection manager.
        """
        options = ["Import local CSV...", "Import SQLite Database...", "Real-time Kafka/MQTT Stream (Simulated)...", "Snowflake Cloud Warehouse (Simulated)..."]
        item, ok = QInputDialog.getItem(self, "Afterday Get Data", "Select enterprise data source:", options, 0, False)
        if ok and item:
            if "CSV" in item:
                path, _ = QFileDialog.getOpenFileName(self, "Open CSV File", "", "CSV Files (*.csv)")
                if path:
                    try:
                        df = self.conn_manager.load_csv(path)
                        q_name = os.path.splitext(os.path.basename(path))[0]
                        self.doc_state.package.datasets[q_name] = df.to_json(orient='records')
                        self.refresh_fields_tree()
                        self.apply_visual_properties()
                        self.rebuild_model_canvas()
                    except Exception as e:
                        QMessageBox.critical(self, "Data Ingestion Failed", str(e))
            elif "SQLite" in item:
                path, _ = QFileDialog.getOpenFileName(self, "Open SQLite DB", "", "DB Files (*.db *.sqlite)")
                if path:
                    query, ok_q = QInputDialog.getText(self, "SQLite Query", "Enter SQL SELECT Query:", text="SELECT * FROM main")
                    if ok_q:
                        try:
                            df = self.conn_manager.load_sqlite(path, query)
                            self.doc_state.package.datasets["SQLiteTable"] = df.to_json(orient='records')
                            self.refresh_fields_tree()
                            self.apply_visual_properties()
                            self.rebuild_model_canvas()
                        except Exception as e:
                            QMessageBox.critical(self, "SQLite Load Error", str(e))
            elif "Stream" in item:
                df = self.conn_manager.fetch_mock_streaming_data("Kafka")
                self.doc_state.package.datasets["Kafka_Stream"] = df.to_json(orient='records')
                self.refresh_fields_tree()
                self.apply_visual_properties()
                self.rebuild_model_canvas()
                QMessageBox.information(self, "Stream Ingested", "Simulated real-time Kafka stream ingested (100 rows fetched).")
            elif "Snowflake" in item:
                df = self.conn_manager.fetch_mock_enterprise_db("Snowflake")
                self.doc_state.package.datasets["Snowflake_Warehouse"] = df.to_json(orient='records')
                self.refresh_fields_tree()
                self.apply_visual_properties()
                self.rebuild_model_canvas()
                QMessageBox.information(self, "Warehouse Ingested", "Simulated Snowflake tables ingested successfully (100 rows).")

    def new_project(self):
        self.doc_state = DocumentState()
        self.load_sample_data()
        self.apply_visual_properties()
        self.rebuild_model_canvas()
        self.status.showMessage("Created new blank BI project workspace.")

    def open_project(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open Afterday Project", "", "Afterday BI Files (*.afterday)")
        if path:
            try:
                pkg = AfterdayFilePackage()
                pkg.load(path)
                self.doc_state = DocumentState(pkg)
                self.refresh_fields_tree()
                self.apply_visual_properties()
                self.rebuild_model_canvas()
                self.status.showMessage(f"Project loaded: {path}")
            except Exception as e:
                QMessageBox.critical(self, "Load Project Failed", f"Decryption/Signature validation failed or corrupt file.\nDetails: {str(e)}")

    def save_project(self):
        # Trigger standard Save As if no file has been saved yet
        self.save_project_as()

    def save_project_as(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save Afterday Project", "", "Afterday BI Files (*.afterday)")
        if path:
            if not path.endswith(".afterday"):
                path += ".afterday"
            try:
                self.doc_state.package.save(path)
                self.status.showMessage(f"Project successfully saved and encrypted: {path}")
            except Exception as e:
                QMessageBox.critical(self, "Save Project Failed", str(e))

    def export_packaged_file(self):
        """
        Explicit option to Export/Package the file with all datasets, measures, and visual properties.
        """
        path, _ = QFileDialog.getSaveFileName(self, "Export Packaged Report", "", "Afterday Packaged Report (*.afterday)")
        if path:
            if not path.endswith(".afterday"):
                path += ".afterday"
            try:
                self.doc_state.package.save(path)
                QMessageBox.information(self, "Export Complete", f"Successfully exported fully signed .afterday packaged file to:\n{path}")
            except Exception as e:
                QMessageBox.critical(self, "Export Failed", str(e))
