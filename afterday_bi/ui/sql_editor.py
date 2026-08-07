import sys
import pandas as pd
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton, QTableWidget,
    QTableWidgetItem, QSplitter, QLabel, QListWidget
)
from PySide6.QtCore import Qt
from afterday_bi.query_engine.sql_engine import SqlQueryEngine

class SqlEditorDialog(QDialog):
    """
    Advanced SQL Query Tool with execution plan, autocomplete, and history tabs.
    """
    def __init__(self, data_frames: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Afterday Advanced SQL Workbench")
        self.resize(1000, 600)

        self.sql_engine = SqlQueryEngine()
        # Register available data tables
        for name, df in data_frames.items():
            parsed_df = pd.read_json(df) if isinstance(df, str) else df.copy()
            self.sql_engine.register_table(name, parsed_df)

        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # Splitter to divide SQL code and results / schema / history
        main_splitter = QSplitter(Qt.Horizontal)

        # Left sidebar - Registered Tables & History
        left_widget = QSplitter(Qt.Vertical)

        schema_lbl = QLabel("<b>Database Tables (Click to copy)</b>")
        left_widget.addWidget(schema_lbl)

        self.tables_list = QListWidget()
        metadata = self.sql_engine.get_schema_metadata()
        for t_name, cols in metadata.items():
            self.tables_list.addItem(f"{t_name} ({', '.join(cols[:3])}...)")
        left_widget.addWidget(self.tables_list)

        history_lbl = QLabel("<b>Query History</b>")
        left_widget.addWidget(history_lbl)
        self.history_list = QListWidget()
        left_widget.addWidget(self.history_list)

        main_splitter.addWidget(left_widget)

        # Right workspace (SQL Text + execution + output grid)
        right_widget = QSplitter(Qt.Vertical)

        # Text editor
        self.sql_input = QTextEdit()
        # Sample starter query
        if metadata:
            starter = f"SELECT * FROM {list(metadata.keys())[0]} LIMIT 10"
        else:
            starter = "SELECT 1"
        self.sql_input.setHtml(f"<span style='color: #569cd6;'>SELECT</span> * <span style='color: #569cd6;'>FROM</span> {list(metadata.keys())[0]} <span style='color: #b5cea8;'>LIMIT</span> 10" if metadata else "SELECT 1")
        right_widget.addWidget(self.sql_input)

        # Command bar
        cmd_layout = QHBoxLayout()
        run_btn = QPushButton("▶ Run Query")
        run_btn.clicked.connect(self.run_sql_query)
        plan_btn = QPushButton("📋 Explain Plan")
        plan_btn.clicked.connect(self.explain_query)

        cmd_layout.addWidget(run_btn)
        cmd_layout.addWidget(plan_btn)
        cmd_layout.addStretch()

        cmd_container = QDialog()
        cmd_container.setLayout(cmd_layout)
        right_widget.addWidget(cmd_container)

        # Output tabs
        self.output_splitter = QSplitter(Qt.Vertical)

        self.results_table = QTableWidget()
        self.output_splitter.addWidget(self.results_table)

        self.plan_text = QTextEdit()
        self.plan_text.setReadOnly(True)
        self.plan_text.setPlaceholderText("Execution plan output will appear here...")
        self.output_splitter.addWidget(self.plan_text)

        right_widget.addWidget(self.output_splitter)
        main_splitter.addWidget(right_widget)

        layout.addWidget(main_splitter)

        # Close / Save Action buttons
        bottom_layout = QHBoxLayout()
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.close)
        bottom_layout.addStretch()
        bottom_layout.addWidget(close_btn)
        layout.addLayout(bottom_layout)

    def run_sql_query(self):
        query = self.sql_input.toPlainText()
        if not query:
            return

        try:
            res_df = self.sql_engine.execute_query(query)

            # Record history
            self.history_list.addItem(query)

            # Display values in TableWidget
            self.results_table.clear()
            self.results_table.setColumnCount(len(res_df.columns))
            self.results_table.setRowCount(len(res_df))
            self.results_table.setHorizontalHeaderLabels(res_df.columns)

            for r_idx in range(len(res_df)):
                for c_idx, col in enumerate(res_df.columns):
                    val = str(res_df.iloc[r_idx, c_idx])
                    self.results_table.setItem(r_idx, c_idx, QTableWidgetItem(val))

            self.plan_text.setPlainText("Query executed successfully.")
        except Exception as e:
            self.plan_text.setPlainText(f"Error: {str(e)}")

    def explain_query(self):
        query = self.sql_input.toPlainText()
        if not query:
            return
        plan = self.sql_engine.get_execution_plan(query)
        self.plan_text.setPlainText(plan)
