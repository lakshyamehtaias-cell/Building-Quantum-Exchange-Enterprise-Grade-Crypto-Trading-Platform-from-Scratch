import sys
import pandas as pd
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QTreeWidget, QTreeWidgetItem, QPushButton, QComboBox, QLabel, QLineEdit,
    QSplitter, QHeaderView, QMessageBox
)
from PySide6.QtCore import Qt
from afterday_bi.query_engine.editor import QueryTransformer, DataProfiler

class QueryEditorDialog(QDialog):
    """
    Query Editor window, mirroring Power Query.
    Provides applied steps navigation, transformations side-bar, and column-quality profiling.
    """
    def __init__(self, data_frames: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Afterday Query Editor (Power Query Mode)")
        self.resize(1100, 700)

        self.data_frames = {k: pd.read_json(v) if isinstance(v, str) else v.copy() for k, v in data_frames.items()}
        self.applied_steps = {k: ["Source"] for k in self.data_frames.keys()}
        self.selected_query = list(self.data_frames.keys())[0] if self.data_frames else None

        # UI Elements
        self.setup_ui()
        self.load_query_list()
        self.refresh_preview()

    def setup_ui(self):
        main_layout = QHBoxLayout(self)

        # Left Panel: Queries List
        self.left_splitter = QSplitter(Qt.Horizontal)

        self.query_tree = QTreeWidget()
        self.query_tree.setHeaderLabel("Queries")
        self.query_tree.itemClicked.connect(self.on_query_selected)
        self.left_splitter.addWidget(self.query_tree)

        # Center Panel: Preview & Applied steps
        center_widget = QSplitter(Qt.Vertical)

        # Top Transformations bar
        trans_bar = QHBoxLayout()
        self.col_combo = QComboBox()
        self.op_combo = QComboBox()
        self.op_combo.addItems(["Rename", "Split By Delimiter", "Filter > 100", "Replace Value", "Group By Sum"])
        self.val_input = QLineEdit()
        self.val_input.setPlaceholderText("Parameter...")

        apply_btn = QPushButton("Apply Step")
        apply_btn.clicked.connect(self.apply_transformation)
        trans_bar.addWidget(QLabel("Column:"))
        trans_bar.addWidget(self.col_combo)
        trans_bar.addWidget(QLabel("Operation:"))
        trans_bar.addWidget(self.op_combo)
        trans_bar.addWidget(self.val_input)
        trans_bar.addWidget(apply_btn)

        trans_container = QDialog()
        trans_container.setLayout(trans_bar)
        center_widget.addWidget(trans_container)

        # Data Grid preview
        self.preview_table = QTableWidget()
        center_widget.addWidget(self.preview_table)

        self.left_splitter.addWidget(center_widget)

        # Right Panel: Applied Steps list & Data Profiling
        right_panel = QSplitter(Qt.Vertical)

        self.steps_list = QTreeWidget()
        self.steps_list.setHeaderLabel("Applied Steps")
        right_panel.addWidget(self.steps_list)

        self.profile_tree = QTreeWidget()
        self.profile_tree.setHeaderLabel("Column Profiling")
        self.profile_tree.setColumnCount(2)
        self.profile_tree.setHeaderLabels(["Metric", "Value"])
        right_panel.addWidget(self.profile_tree)

        self.left_splitter.addWidget(right_panel)
        main_layout.addWidget(self.left_splitter)

        # Action Buttons (OK / Cancel)
        bottom_layout = QHBoxLayout()
        save_btn = QPushButton("Close & Apply")
        save_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        bottom_layout.addStretch()
        bottom_layout.addWidget(save_btn)
        bottom_layout.addWidget(cancel_btn)

        container_layout = QVBoxLayout()
        container_layout.addWidget(self.left_splitter)
        container_layout.addLayout(bottom_layout)
        self.setLayout(container_layout)

    def load_query_list(self):
        self.query_tree.clear()
        for q_name in self.data_frames.keys():
            item = QTreeWidgetItem([q_name])
            self.query_tree.addTopLevelItem(item)

    def on_query_selected(self, item):
        self.selected_query = item.text(0)
        self.refresh_preview()

    def refresh_preview(self):
        if not self.selected_query:
            return

        df = self.data_frames[self.selected_query]

        # Load Columns Combo
        self.col_combo.clear()
        self.col_combo.addItems(df.columns)

        # Load Table preview
        self.preview_table.clear()
        self.preview_table.setColumnCount(len(df.columns))
        self.preview_table.setRowCount(min(len(df), 30))
        self.preview_table.setHorizontalHeaderLabels(df.columns)

        for r_idx in range(min(len(df), 30)):
            for c_idx, col in enumerate(df.columns):
                val = str(df.iloc[r_idx, c_idx])
                self.preview_table.setItem(r_idx, c_idx, QTableWidgetItem(val))

        self.preview_table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)

        # Refresh Applied Steps
        self.steps_list.clear()
        for step in self.applied_steps.get(self.selected_query, ["Source"]):
            self.steps_list.addTopLevelItem(QTreeWidgetItem([step]))

        # Refresh Profiling
        self.profile_tree.clear()
        profile_metrics = DataProfiler.profile_dataframe(df)
        for col, metrics in profile_metrics.items():
            col_node = QTreeWidgetItem([col, f"Type: {metrics['type']}"])
            self.profile_tree.addTopLevelItem(col_node)
            col_node.addChild(QTreeWidgetItem(["Distinct Values", str(metrics["distinct"])]))
            col_node.addChild(QTreeWidgetItem(["Missing count", str(metrics["empty"])]))
            if "mean" in metrics and metrics["mean"] is not None:
                col_node.addChild(QTreeWidgetItem(["Average Value", f"{metrics['mean']:.2f}"]))

    def apply_transformation(self):
        if not self.selected_query:
            return

        col = self.col_combo.currentText()
        op = self.op_combo.currentText()
        param = self.val_input.text()

        df = self.data_frames[self.selected_query]

        try:
            if op == "Rename":
                if not param:
                    raise ValueError("New name cannot be empty.")
                df = QueryTransformer.rename_column(df, col, param)
                step_name = f"Renamed Column '{col}' to '{param}'"
            elif op == "Split By Delimiter":
                delim = param if param else " "
                df = QueryTransformer.split_column(df, col, delim)
                step_name = f"Split Column '{col}'"
            elif op == "Filter > 100":
                df = QueryTransformer.filter_query(df, col, ">", 100)
                step_name = f"Filtered '{col}' > 100"
            elif op == "Replace Value":
                df = QueryTransformer.replace_values(df, col, param, "Replaced")
                step_name = f"Replaced values in '{col}'"
            elif op == "Group By Sum":
                # Find other numeric column or aggregate sales
                df = QueryTransformer.group_by(df, [col], {df.columns[1]: 'sum'})
                step_name = f"Grouped By '{col}'"

            self.data_frames[self.selected_query] = df
            self.applied_steps[self.selected_query].append(step_name)
            self.refresh_preview()
        except Exception as e:
            QMessageBox.critical(self, "Transformation Error", str(e))
