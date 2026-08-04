import os
import sys
import io
import psutil
import json
import sqlite3
import tempfile
import pandas as pd
from typing import Dict, List, Any, Optional

from PySide6.QtCore import Qt, QTimer, Slot, QSize
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QTabWidget, QVBoxLayout,
    QHBoxLayout, QSplitter, QGroupBox, QListWidget, QTableWidget,
    QTableWidgetItem, QLabel, QStatusBar, QPushButton, QFileDialog,
    QInputDialog, QMessageBox, QDialog, QFormLayout, QLineEdit,
    QComboBox, QTextEdit, QSpinBox, QCheckBox, QListWidgetItem
)

from afterday_analytics.core.engine import AnalyticalModel, Table, Relationship, CalculatedMeasure
from afterday_analytics.core.format import AfterdayPackage, generate_rsa_keypair
from afterday_analytics.core.settings import SettingsModule
from afterday_analytics.core.themes import ThemeManager, THEMES
from afterday_analytics.core.autosave import AutosaveManager
from afterday_analytics.core.shortcuts import KeyboardShortcutManager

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

        # Mock keys for signing packages
        self.private_pem, self.public_pem = generate_rsa_keypair()

        # Build UI layout
        self.init_ui()

        # Start status update timer (CPU/Memory/Status tracking)
        self.status_timer = QTimer(self)
        self.status_timer.timeout.connect(self.update_system_metrics)
        self.status_timer.start(2000)

        # Log initial app startup
        self.log_console("System started successfully. Ready to import and model data.")

    def init_ui(self):
        # Apply style palette
        self.apply_app_theme("Corporate")

        # Central widget and main layout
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

        # Center Dashboard Canvas Placeholder
        self.canvas_widget = QWidget(self)
        self.setup_canvas()
        center_splitter.addWidget(self.canvas_widget)

        # Right Sidebar (Properties & Filters)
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

        # Adjust initial size ratios for splitters
        body_splitter.setSizes([450, 250])
        main_layout.addWidget(body_splitter)

        # 3. STATUS BAR
        self.status_bar = QStatusBar(self)
        self.setStatusBar(self.status_bar)
        self.setup_status_bar()

    # --- UI Setup Helpers ---

    def setup_ribbon(self):
        # Tabs: File · Home · Insert · Model · Transform · Visualizations · Dashboard · Share · Extensions · Help
        self.tab_file = QWidget()
        self.tab_home = QWidget()
        self.tab_insert = QWidget()
        self.tab_model = QWidget()
        self.tab_transform = QWidget()
        self.tab_visuals = QWidget()
        self.tab_dashboard = QWidget()
        self.tab_share = QWidget()
        self.tab_extensions = QWidget()
        self.tab_help = QWidget()

        self.ribbon.addTab(self.tab_file, "File")
        self.ribbon.addTab(self.tab_home, "Home")
        self.ribbon.addTab(self.tab_insert, "Insert")
        self.ribbon.addTab(self.tab_model, "Model")
        self.ribbon.addTab(self.tab_transform, "Transform")
        self.ribbon.addTab(self.tab_visuals, "Visualizations")
        self.ribbon.addTab(self.tab_dashboard, "Dashboard")
        self.ribbon.addTab(self.tab_share, "Share")
        self.ribbon.addTab(self.tab_extensions, "Extensions")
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

        # Imports section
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

        btn_refresh = QPushButton("Refresh All", self.tab_home)
        btn_refresh.clicked.connect(self.action_refresh_all)

        layout_home.addWidget(btn_csv)
        layout_home.addWidget(btn_excel)
        layout_home.addWidget(btn_json)
        layout_home.addWidget(btn_parquet)
        layout_home.addWidget(btn_sqlite)
        layout_home.addWidget(btn_refresh)
        layout_home.addStretch()

        # 3. Transform Tab Content (Data Prep)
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
        btn_groupby.clicked.connect(self.action_group_by)
        btn_calc_col = QPushButton("Add Calculated Column", self.tab_transform)
        btn_calc_col.clicked.connect(self.action_add_calculated_column)

        layout_transform.addWidget(btn_rename)
        layout_transform.addWidget(btn_filter)
        layout_transform.addWidget(btn_sort)
        layout_transform.addWidget(btn_dedup)
        layout_transform.addWidget(btn_fill)
        layout_transform.addWidget(btn_groupby)
        layout_transform.addWidget(btn_calc_col)
        layout_transform.addStretch()

        # Placeholders for intermediate ribbon tabs (Insert, Model, Visuals, Dashboard, Share, Extensions, Help)
        for tab_widget, label in [
            (self.tab_insert, "Insert Elements (Phase 2 & 3)"),
            (self.tab_model, "Modeling & Relationships (Phase 2)"),
            (self.tab_visuals, "Advanced Visualizations (Phase 2)"),
            (self.tab_dashboard, "Interactive Dashboards (Phase 3)"),
            (self.tab_share, "Export & Share Report (Phase 4)"),
            (self.tab_extensions, "Plugin SDK Sandboxes (Phase 6)"),
            (self.tab_help, "Local Help, Shortcuts & Docs")
        ]:
            lbl = QLabel(label, tab_widget)
            lbl.setAlignment(Qt.AlignCenter)
            layout = QVBoxLayout(tab_widget)
            layout.addWidget(lbl)

    def setup_left_sidebar(self):
        # Tab 1: Tables List
        self.sidebar_tables_widget = QWidget()
        layout_tables = QVBoxLayout(self.sidebar_tables_widget)
        self.tables_list = QListWidget(self)
        self.tables_list.itemClicked.connect(self.on_table_selected)
        layout_tables.addWidget(self.tables_list)
        self.left_sidebar.addTab(self.sidebar_tables_widget, "Tables")

        # Tab 2: Relationships
        self.sidebar_relationships_widget = QWidget()
        layout_rel = QVBoxLayout(self.sidebar_relationships_widget)
        self.relationships_list = QListWidget(self)
        layout_rel.addWidget(self.relationships_list)
        self.left_sidebar.addTab(self.sidebar_relationships_widget, "Relationships")

        # Tab 3: Measures
        self.sidebar_measures_widget = QWidget()
        layout_meas = QVBoxLayout(self.sidebar_measures_widget)
        self.measures_list = QListWidget(self)
        layout_meas.addWidget(self.measures_list)
        btn_add_meas = QPushButton("Add Calculated Measure", self.sidebar_measures_widget)
        btn_add_meas.clicked.connect(self.action_add_measure)
        layout_meas.addWidget(btn_add_meas)
        self.left_sidebar.addTab(self.sidebar_measures_widget, "Measures")

    def setup_canvas(self):
        layout = QVBoxLayout(self.canvas_widget)
        layout.setContentsMargins(15, 15, 15, 15)

        group_box = QGroupBox("Interactive Dashboard Canvas Workspace (Phase 1 Grid)", self.canvas_widget)
        group_box_layout = QVBoxLayout(group_box)
        group_box_layout.setAlignment(Qt.AlignCenter)

        # Infinite canvas visual representation
        placeholder_text = QLabel(
            "<b>Afterday Analytics Sandbox Canvas</b><br><br>"
            "<i>Drag-and-drop, snapping grid, infinite-scrolling canvas, and layered charts "
            "will activate in <b>Phase 3</b>.</i><br><br>"
            "Use the Top Ribbon to import Excel, CSV, SQLite, JSON, or Parquet datasets.<br>"
            "Manipulate columns and view applied steps in real-time below.",
            group_box
        )
        placeholder_text.setAlignment(Qt.AlignCenter)
        group_box_layout.addWidget(placeholder_text)

        layout.addWidget(group_box)

    def setup_right_sidebar(self):
        # Properties
        widget_props = QWidget()
        layout_props = QVBoxLayout(widget_props)
        layout_props.addWidget(QLabel("<b>Visualization Properties</b>"))
        self.props_list = QListWidget(widget_props)
        self.props_list.addItems(["Type: BarChart", "Title: Auto", "Legend: Enabled", "Tooltip: Dynamic"])
        layout_props.addWidget(self.props_list)
        self.right_sidebar.addTab(widget_props, "Formatting")

        # Filters
        widget_filters = QWidget()
        layout_filters = QVBoxLayout(widget_filters)
        layout_filters.addWidget(QLabel("<b>Active Pipeline Filters</b>"))
        self.filters_list = QListWidget(widget_filters)
        layout_filters.addWidget(self.filters_list)
        self.right_sidebar.addTab(widget_filters, "Filters")

    def setup_bottom_panel(self):
        # 1. Data View Tab
        self.data_view_tab = QWidget()
        layout_data = QVBoxLayout(self.data_view_tab)
        layout_data.setContentsMargins(5, 5, 5, 5)
        self.data_table_widget = QTableWidget(self)
        layout_data.addWidget(self.data_table_widget)
        self.bottom_panel.addTab(self.data_view_tab, "Data View")

        # 2. Query View (Transformation Applied Steps)
        self.query_view_tab = QWidget()
        layout_query = QVBoxLayout(self.query_view_tab)
        layout_query.setContentsMargins(5, 5, 5, 5)
        self.applied_steps_list = QListWidget(self)
        layout_query.addWidget(QLabel("<b>Transformation History (Applied Steps)</b>"))
        layout_query.addWidget(self.applied_steps_list)
        self.bottom_panel.addTab(self.query_view_tab, "Query View")

        # 3. Relationship View Tab
        self.rel_view_tab = QWidget()
        layout_rel_v = QVBoxLayout(self.rel_view_tab)
        self.rel_text_display = QTextEdit(self)
        self.rel_text_display.setReadOnly(True)
        self.rel_text_display.setText("Establish Relationships via 'Model' Ribbon or custom pipeline.\nNo active connections loaded.")
        layout_rel_v.addWidget(self.rel_text_display)
        self.bottom_panel.addTab(self.rel_view_tab, "Relationship Schema")

        # 4. Console Log Tab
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

        # Stylesheet utilizing PySide6 palettes and styles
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

    # --- System Metrics Thread / Timer Trigger ---

    @Slot()
    def update_system_metrics(self):
        try:
            cpu = psutil.cpu_percent()
            mem_bytes = psutil.Process(os.getpid()).memory_info().rss
            mem_mb = int(mem_bytes / (1024 * 1024))
            self.status_lbl_metrics.setText(f"CPU: {cpu}% | RAM: {mem_mb}MB")
        except Exception:
            self.status_lbl_metrics.setText("CPU: N/A | RAM: N/A")

    def log_console(self, text: str):
        self.console_log.append(f"[INFO] {text}")

    # --- Data Pipeline & Import Handlers ---

    def register_new_table(self, name: str, df: pd.DataFrame):
        """Registers a pandas DataFrame as a raw dataset in the pipeline."""
        self.raw_dfs[name] = df
        self.transformation_history[name] = [{"op": "source", "name": f"Source ({name})"}]
        self.apply_transformation_pipeline(name)
        self.update_tables_list()
        self.log_console(f"Registered table '{name}' with {len(df)} rows and {len(df.columns)} columns.")

    def apply_transformation_pipeline(self, table_name: str):
        """Processes raw dataframe through all logged transformation history steps."""
        if table_name not in self.raw_dfs:
            return

        df = self.raw_dfs[table_name].copy()
        steps = self.transformation_history.get(table_name, [])

        # Execute each step sequentially (Power Query Applied Steps model)
        for idx, step in enumerate(steps):
            op = step.get("op")
            params = step.get("params", {})

            try:
                if op == "source":
                    # Initial dataset, no-op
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

                    # Convert types for comparison if possible
                    if col in df.columns:
                        if operator == "==":
                            df = df[df[col].astype(str) == str(value)]
                        elif operator == "!=":
                            df = df[df[col].astype(str) != str(value)]
                        else:
                            # Numeric comparisons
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
                    cols = params.get("columns")
                    if cols:
                        # filter valid columns
                        valid_cols = [c for c in cols if c in df.columns]
                        if valid_cols:
                            df = df.drop_duplicates(subset=valid_cols)
                    else:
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
                        # Groupby aggregates
                        df = df.groupby(valid_grp).agg({agg_col: agg_func}).reset_index()
                elif op == "add_calculated_column":
                    col_name = params["new_column_name"]
                    expr = params["expression"]
                    # Quick safe math evaluation for calculated column
                    # e.g., if columns exist, evaluate df.eval() or row-by-row
                    try:
                        df[col_name] = df.eval(expr)
                    except Exception:
                        # Fallback simple evaluation or element-wise
                        df[col_name] = expr
            except Exception as e:
                self.log_console(f"Error applying transformation step {idx} ({op}): {e}")

        # Store fully transformed result
        self.transformed_dfs[table_name] = df

        # Load table into Analytical Model
        col_list = list(df.columns)
        row_list = df.values.tolist()

        # Convert numeric values in rows for compliance with AnalyticalModel Table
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

        # Trigger update to views if currently active table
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

    # --- Data Prep UI Transforms Actions ---

    def get_current_table_name(self) -> Optional[str]:
        item = self.tables_list.currentItem()
        return item.text() if item else None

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

        # Simple duplicates removal (all columns or selected)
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

    def add_transformation_step(self, table_name: str, step: Dict[str, Any]):
        """Appends a new transformation step to table history and re-evaluates."""
        if table_name not in self.transformation_history:
            self.transformation_history[table_name] = []
        self.transformation_history[table_name].append(step)
        self.apply_transformation_pipeline(table_name)
        self.log_console(f"Applied Step to '{table_name}': {step['name']}")

    # --- Table UI Updates ---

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

        # 1. Update Data View Table
        self.data_table_widget.clear()
        self.data_table_widget.setColumnCount(len(df.columns))
        self.data_table_widget.setRowCount(min(len(df), 500)) # Limit view rendering to 500 rows for speed
        self.data_table_widget.setHorizontalHeaderLabels(list(df.columns))

        # Populate rows
        for r_idx in range(min(len(df), 500)):
            row_data = df.iloc[r_idx]
            for c_idx, val in enumerate(row_data):
                item = QTableWidgetItem(str(val))
                self.data_table_widget.setItem(r_idx, c_idx, item)

        # 2. Update Applied Steps List
        self.applied_steps_list.clear()
        steps = self.transformation_history.get(table_name, [])
        for idx, step in enumerate(steps):
            self.applied_steps_list.addItem(f"{idx + 1}. {step['name']}")

    # --- Project Management (File Tab Actions) ---

    @Slot()
    def action_new_project(self):
        self.model = AnalyticalModel()
        self.raw_dfs.clear()
        self.transformed_dfs.clear()
        self.transformation_history.clear()
        self.update_tables_list()
        self.data_table_widget.clear()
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

                # Unpack and load all tables
                self.action_new_project()
                for tbl_name, csv_content in results["datasets"].items():
                    df = pd.read_csv(io.StringIO(csv_content)) if hasattr(io, "StringIO") else pd.read_csv(temp_file_for_csv(csv_content))
                    self.register_new_table(tbl_name, df)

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
                # Convert active tables to CSV contents
                datasets = {}
                for name, df in self.transformed_dfs.items():
                    csv_io = io.StringIO() if hasattr(io, "StringIO") else None
                    if csv_io:
                        df.to_csv(csv_io, index=False)
                        datasets[name] = csv_io.getvalue()
                    else:
                        # Fallback
                        with tempfile.NamedTemporaryFile(mode="w+", suffix=".csv", delete=False) as f:
                            df.to_csv(f.name, index=False)
                            f.seek(0)
                            datasets[name] = f.read()
                        os.unlink(f.name)

                dash_data = {
                    "title": "Quarterly Reports Suite",
                    "pages": ["Overview"],
                    "visualizations": []
                }

                pkg_bytes = AfterdayPackage.create_package(
                    dashboard_data=dash_data,
                    datasets=datasets,
                    password=password if ok_p and password else None,
                    private_key_pem=self.private_pem
                )

                with open(filepath, "wb") as f:
                    f.write(pkg_bytes)

                self.log_console(f"Package written to: {filepath} ({len(pkg_bytes)} bytes)")
                QMessageBox.information(self, "Package Exported", "Report Package saved successfully!")
            except Exception as e:
                QMessageBox.critical(self, "Save Package Failed", f"Could not generate package: {e}")

    @Slot()
    def action_refresh_all(self):
        """Forces full pipeline re-processing of all raw source tables."""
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

# Support helpers
def temp_file_for_csv(content: str) -> str:
    with tempfile.NamedTemporaryFile(mode="w+", suffix=".csv", delete=False) as f:
        f.write(content)
        return f.name

def main():
    # Setup App with headless capability if requested
    os.environ["QT_QPA_PLATFORM"] = os.getenv("QT_QPA_PLATFORM", "xcb")
    app = QApplication(sys.argv)

    window = DesktopBIApp()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
