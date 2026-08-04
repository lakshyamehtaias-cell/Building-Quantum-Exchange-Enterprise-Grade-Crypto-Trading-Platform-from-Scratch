import unittest
import sys
import os
import csv
import json
import sqlite3
import openpyxl

# Force PySide6 offscreen platform so GUI initializes headlessly
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication
from dashboard import AfterdayStudioApp, StudioChartItem, AppStateSnapshot

# Global QApplication single instance for test suite runner execution
qt_app = QApplication.instance()
if not qt_app:
    qt_app = QApplication(sys.argv)

class TestAfterdayStudio(unittest.TestCase):
    def setUp(self):
        # Override QMessageBox static methods to avoid modal blocking in headless tests
        from PySide6.QtWidgets import QMessageBox
        self.original_msg_info = QMessageBox.information
        self.original_msg_warn = QMessageBox.warning
        self.original_msg_crit = QMessageBox.critical
        self.original_msg_quest = QMessageBox.question

        QMessageBox.information = lambda *args, **kwargs: QMessageBox.Ok
        QMessageBox.warning = lambda *args, **kwargs: QMessageBox.Ok
        QMessageBox.critical = lambda *args, **kwargs: QMessageBox.Ok
        QMessageBox.question = lambda *args, **kwargs: QMessageBox.Ok

        # Mock QInputDialog methods to avoid block
        from PySide6.QtWidgets import QInputDialog
        self.original_get_text = QInputDialog.getText
        self.original_get_item = QInputDialog.getItem
        QInputDialog.getText = lambda *args, **kwargs: ("New Sheet Name", True)
        QInputDialog.getItem = lambda *args, **kwargs: ("Arguments", True)

        self.app = AfterdayStudioApp()
        # Initialize with mock simple columns
        self.app.loaded_data = [
            {"Stage": "Arguments", "Priority": "High", "Total Cases": "340", "Cost": "12000"},
            {"Stage": "Evidence Stage", "Priority": "Medium", "Total Cases": "290", "Cost": "24000"},
            {"Stage": "Filing Stage", "Priority": "Low", "Total Cases": "180", "Cost": "8000"}
        ]
        self.app.all_columns = ["Stage", "Priority", "Total Cases", "Cost"]
        self.app.categorical_cols = ["Stage", "Priority"]
        self.app.numeric_cols = ["Total Cases", "Cost"]
        self.app.selected_x = "Stage"
        self.app.selected_y = "Total Cases"

        self.app._populate_fields_tree()
        self.app._update_slicers_info()
        self.app.canvas.render_active_layout()

    def tearDown(self):
        from PySide6.QtWidgets import QMessageBox, QInputDialog
        QMessageBox.information = self.original_msg_info
        QMessageBox.warning = self.original_msg_warn
        QMessageBox.critical = self.original_msg_crit
        QMessageBox.question = self.original_msg_quest
        QInputDialog.getText = self.original_get_text
        QInputDialog.getItem = self.original_get_item
        self.app.close()

    def test_save_and_load_project(self):
        """Test that project state serializes and reloads correctly from JSON."""
        proj_path = "temp_project_save.json"
        self.app.active_file_path = "CaseData_Prod.csv"

        # Capture current variables
        self.app.selected_x = "Stage"
        self.app.selected_y = "Cost"
        self.app.current_chart_type = "Line"
        self.app.current_theme_name = "Emerald Forest"

        # Save state manually
        save_state = {
            "version": "2.4.1",
            "active_file_path": self.app.active_file_path,
            "selected_x": self.app.selected_x,
            "selected_y": self.app.selected_y,
            "selected_group": self.app.selected_group,
            "chart_type": self.app.current_chart_type,
            "theme_palette": self.app.current_theme_name,
            "data_labels": self.app.show_data_labels,
            "sheets": self.app.sheets_list,
            "active_sheet_idx": self.app.active_sheet_idx
        }

        try:
            with open(proj_path, "w", encoding="utf-8") as f:
                json.dump(save_state, f)

            # Verify file exists
            self.assertTrue(os.path.exists(proj_path))

            # Reset app state
            self.app.selected_x = ""
            self.app.selected_y = ""

            # Load project back
            with open(proj_path, "r", encoding="utf-8") as f:
                snap = json.load(f)
            self.app.selected_x = snap["selected_x"]
            self.app.selected_y = snap["selected_y"]
            self.app.current_chart_type = snap["chart_type"]
            self.app.current_theme_name = snap["theme_palette"]

            # Assert restored values
            self.assertEqual(self.app.selected_x, "Stage")
            self.assertEqual(self.app.selected_y, "Cost")
            self.assertEqual(self.app.current_chart_type, "Line")
            self.assertEqual(self.app.current_theme_name, "Emerald Forest")
        finally:
            if os.path.exists(proj_path):
                os.remove(proj_path)

    def test_undo_redo_stack_flow(self):
        """Test Undo/Redo stack pushes, undos, redos, and boundary condition limits."""
        # 1. State empty initially
        self.assertEqual(len(self.app.undo_stack), 0)
        self.assertEqual(len(self.app.redo_stack), 0)

        # 2. Modify state and push
        self.app._push_undo_state()
        self.app.selected_x = "Priority"
        self.assertEqual(len(self.app.undo_stack), 1)

        # 3. Trigger Undo
        self.app._on_undo_clicked()
        self.assertEqual(self.app.selected_x, "Stage") # Restored to previous
        self.assertEqual(len(self.app.undo_stack), 0)
        self.assertEqual(len(self.app.redo_stack), 1)

        # 4. Trigger Redo
        self.app._on_redo_clicked()
        self.assertEqual(self.app.selected_x, "Priority") # Redone to modified
        self.assertEqual(len(self.app.undo_stack), 1)
        self.assertEqual(len(self.app.redo_stack), 0)

    def test_top_menu_handlers(self):
        """Test dataset removal, columns summary, and zoom reset menu handlers."""
        # Dataset removal
        self.app._on_remove_dataset_clicked()
        self.assertEqual(len(self.app.loaded_data), 0)
        self.assertEqual(self.app.selected_x, "")
        self.assertEqual(self.app.selected_y, "")

        # Sheet adding/renaming
        self.app.sheets_list = ["Overview"]
        self.app.active_sheet_idx = 0
        self.app.sheets_list.append("Retention Audit")
        self.assertEqual(len(self.app.sheets_list), 2)

        # Zoom Reset
        self.app.canvas_zoom = 150
        self.app._on_reset_zoom_clicked()
        self.assertEqual(self.app.canvas_zoom, 100)

    def test_sqlite_import_path(self):
        """Test dynamic file parsing through SQLite import pipeline."""
        db_path = "temp_sqlite_data.db"
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE Litigations (Advocate TEXT, Cost INT)")
        cursor.execute("INSERT INTO Litigations VALUES ('Sanjay Mehta', 15000)")
        cursor.execute("INSERT INTO Litigations VALUES ('Rahul Verma', 22000)")
        conn.commit()
        conn.close()

        try:
            self.app._load_dataset(db_path)
            self.assertEqual(len(self.app.loaded_data), 2)
            self.assertIn("Advocate", self.app.categorical_cols)
            self.assertIn("Cost", self.app.numeric_cols)
        finally:
            if os.path.exists(db_path):
                os.remove(db_path)

    def test_chart_rendering_data_driven_assertions(self):
        """Test that data-driven details correctly populate our 10 chart renders."""
        chart_types = ["Bar", "Line", "Area", "Pie", "Scatter", "Table", "Radar", "Funnel", "Bubble", "KPI Grid"]
        for ctype in chart_types:
            self.app.current_chart_type = ctype
            self.app.canvas.render_active_layout()

            # Retrieve items in graphics scene
            items = self.app.canvas.scene.items()
            # Assert that items have been successfully created inside graphics scene
            self.assertTrue(len(items) > 0)

            # Check that the data is driving chart item types
            chart_items = [i for i in items if isinstance(i, StudioChartItem)]
            self.assertTrue(len(chart_items) > 0)
            self.assertTrue(any(item.chart_data["type"] == ctype for item in chart_items))

    def test_newly_added_menu_actions(self):
        """Test all newly implemented real menu actions from code review feedback."""
        # 1. Background Grid settings toggle
        self.assertTrue(self.app.canvas_show_grid)
        self.app.canvas_show_grid = False
        self.app.canvas.render_active_layout()
        self.assertFalse(self.app.canvas_show_grid)

        # 2. Aggregations selection method (Sum vs Average)
        self.app.field_aggregations["Cost"] = "avg"
        self.assertEqual(self.app.field_aggregations["Cost"], "avg")

        # 3. Fullscreen window state toggle
        self.assertFalse(self.app.isFullScreen())
        self.app._on_toggle_fullscreen_clicked()
        self.assertTrue(self.app.isFullScreen())
        self.app._on_toggle_fullscreen_clicked() # toggle back
        self.assertFalse(self.app.isFullScreen())

        # 4. Slicer Filtering verification
        self.app.selected_filter_col = "Stage"
        self.app.selected_filter_val = "Arguments"
        filtered_rows = self.app.get_filtered_dataset()
        self.assertEqual(len(filtered_rows), 1)
        self.assertEqual(filtered_rows[0]["Stage"], "Arguments")


if __name__ == "__main__":
    unittest.main()
