import unittest
import os
import sys
import tempfile
import shutil
import pandas as pd
from PySide6.QtWidgets import QApplication

# Force offscreen QPA platform for headless testing
os.environ["QT_QPA_PLATFORM"] = "offscreen"

# Ensure QApplication is initialized exactly once per test run
qt_app = QApplication.instance()
if not qt_app:
    qt_app = QApplication([])

from afterday_analytics.desktop import DesktopBIApp, temp_file_for_csv
from afterday_analytics.core.engine import Table, Relationship, CalculatedMeasure

class TestDesktopBIApp(unittest.TestCase):
    def setUp(self):
        self.app_window = DesktopBIApp()
        self.test_dir = tempfile.mkdtemp()

    def tearDown(self):
        self.app_window.close()
        shutil.rmtree(self.test_dir)

    def test_gui_initialization(self):
        """Test that Desktop MainWindow, ribbon, and layout initialize cleanly."""
        self.assertEqual(self.app_window.windowTitle(), "Afterday Analytics — Desktop BI Suite")
        self.assertEqual(self.app_window.ribbon.count(), 10) # 10 Ribbon Tabs
        self.assertIsNotNone(self.app_window.left_sidebar)
        self.assertIsNotNone(self.app_window.bottom_panel)
        self.assertIsNotNone(self.app_window.data_table_widget)

    def test_data_pipeline_imports(self):
        """Test registering raw dataframe and generating initial Source step."""
        df = pd.DataFrame({"ID": [1, 2, 3], "Amount": [10.5, 20.0, 15.2], "Tag": ["A", "B", "A"]})
        self.app_window.register_new_table("Sales", df)

        self.assertIn("Sales", self.app_window.raw_dfs)
        self.assertIn("Sales", self.app_window.transformed_dfs)
        self.assertEqual(len(self.app_window.transformation_history["Sales"]), 1)
        self.assertEqual(self.app_window.transformation_history["Sales"][0]["op"], "source")

        # Verify registration in underlying AnalyticalModel
        model_tables = self.app_window.model.tables
        self.assertIn("Sales", model_tables)
        self.assertEqual(len(model_tables["Sales"].rows), 3)

    def test_transformation_rename_column(self):
        """Test Rename Column step in the pipeline."""
        df = pd.DataFrame({"ID": [1, 2], "Amount": [10.5, 20.0]})
        self.app_window.register_new_table("Sales", df)

        self.app_window.add_transformation_step("Sales", {
            "op": "rename_column",
            "name": "Renamed Col",
            "params": {"old_col": "Amount", "new_col": "Revenue"}
        })

        trans_df = self.app_window.transformed_dfs["Sales"]
        self.assertIn("Revenue", trans_df.columns)
        self.assertNotIn("Amount", trans_df.columns)

    def test_transformation_filter_rows(self):
        """Test Filter Rows step in the pipeline."""
        df = pd.DataFrame({"ID": [1, 2, 3], "Amount": [10.0, 20.0, 30.0], "Tag": ["A", "B", "A"]})
        self.app_window.register_new_table("Sales", df)

        # Equal string filter
        self.app_window.add_transformation_step("Sales", {
            "op": "filter_rows",
            "name": "Filter Tag == A",
            "params": {"column": "Tag", "operator": "==", "value": "A"}
        })
        trans_df = self.app_window.transformed_dfs["Sales"]
        self.assertEqual(len(trans_df), 2)

        # Greater than comparison
        self.app_window.add_transformation_step("Sales", {
            "op": "filter_rows",
            "name": "Filter Amount > 15",
            "params": {"column": "Amount", "operator": ">", "value": "15"}
        })
        trans_df = self.app_window.transformed_dfs["Sales"]
        self.assertEqual(len(trans_df), 1)
        self.assertEqual(trans_df.iloc[0]["ID"], 3)

    def test_transformation_sort_rows(self):
        """Test Sort Rows step in the pipeline."""
        df = pd.DataFrame({"ID": [2, 1, 3], "Value": [10, 50, 20]})
        self.app_window.register_new_table("Sales", df)

        # Sort descending
        self.app_window.add_transformation_step("Sales", {
            "op": "sort_rows",
            "name": "Sort Value Desc",
            "params": {"column": "Value", "ascending": False}
        })
        trans_df = self.app_window.transformed_dfs["Sales"]
        self.assertEqual(trans_df.iloc[0]["ID"], 1)
        self.assertEqual(trans_df.iloc[2]["ID"], 2)

    def test_transformation_remove_duplicates(self):
        """Test Remove Duplicates step in the pipeline."""
        df = pd.DataFrame({"ID": [1, 1, 2], "Tag": ["A", "A", "B"]})
        self.app_window.register_new_table("Sales", df)

        self.app_window.add_transformation_step("Sales", {
            "op": "remove_duplicates",
            "name": "Remove Dups",
            "params": {}
        })
        trans_df = self.app_window.transformed_dfs["Sales"]
        self.assertEqual(len(trans_df), 2)

    def test_transformation_fill_missing(self):
        """Test Fill Missing step in the pipeline."""
        df = pd.DataFrame({"ID": [1, 2], "Value": [10, None]})
        self.app_window.register_new_table("Sales", df)

        self.app_window.add_transformation_step("Sales", {
            "op": "fill_missing",
            "name": "Fill Nulls",
            "params": {"column": "Value", "value": 99}
        })
        trans_df = self.app_window.transformed_dfs["Sales"]
        self.assertEqual(trans_df.iloc[1]["Value"], 99)

    def test_transformation_group_by(self):
        """Test Group By step in the pipeline."""
        df = pd.DataFrame({"Region": ["East", "West", "East"], "Sales": [100, 200, 150]})
        self.app_window.register_new_table("Sales", df)

        self.app_window.add_transformation_step("Sales", {
            "op": "group_by",
            "name": "Group Region SUM Sales",
            "params": {"group_cols": ["Region"], "agg_col": "Sales", "agg_func": "SUM"}
        })
        trans_df = self.app_window.transformed_dfs["Sales"]
        self.assertEqual(len(trans_df), 2)
        east_row = trans_df[trans_df["Region"] == "East"]
        self.assertEqual(east_row.iloc[0]["Sales"], 250)

    def test_transformation_add_calculated_column(self):
        """Test Add Calculated Column step in the pipeline."""
        df = pd.DataFrame({"Quantity": [2, 5], "UnitPrice": [10.0, 4.0]})
        self.app_window.register_new_table("Sales", df)

        self.app_window.add_transformation_step("Sales", {
            "op": "add_calculated_column",
            "name": "Add TotalAmount",
            "params": {"new_column_name": "TotalAmount", "expression": "Quantity * UnitPrice"}
        })
        trans_df = self.app_window.transformed_dfs["Sales"]
        self.assertEqual(trans_df.iloc[0]["TotalAmount"], 20.0)
        self.assertEqual(trans_df.iloc[1]["TotalAmount"], 20.0)

    def test_calculated_measures_registration(self):
        """Test creating and evaluating calculated measures over loaded data."""
        df = pd.DataFrame({"ID": [1, 2, 3], "Revenue": [100.0, 250.0, 150.0]})
        self.app_window.register_new_table("Sales", df)

        # Let's create a measure programmatically on the model
        meas = CalculatedMeasure("TotalRevenue", "Sales", "Revenue", "SUM")
        self.app_window.model.add_measure(meas)

        # Run query and evaluate
        res = self.app_window.model.query("Sales", {}, ["TotalRevenue"])
        self.assertEqual(res["TotalRevenue"], 500.0)

    def test_sheets_story_wells(self):
        """Test Sheets pages creation, story point presentation, and drop wells attributes."""
        # 1. Test sheet tab adding
        initial_tabs = self.app_window.sheets_tab_widget.count()
        self.app_window.add_new_sheet_canvas("New Test Sheet")
        self.assertEqual(self.app_window.sheets_tab_widget.count(), initial_tabs + 1)

        # 2. Test Dropwell attribute additions
        df = pd.DataFrame({"X_Attribute": ["A", "B"], "Y_Metric": [10, 20]})
        self.app_window.register_new_table("Sales", df)

        # Select table in list programmatically to ensure current table is resolved
        self.app_window.tables_list.setCurrentRow(0)

        canvas = self.app_window.get_current_canvas()
        card = canvas.add_card("v1", "Chart", "BarChart", 10, 10, 100, 100)
        self.app_window.on_card_selected(card)
        self.app_window.x_well.addItem("X_Attribute")
        self.app_window.y_well.addItem("Y_Metric")
        self.app_window.on_well_changed("X_Well", "X_Attribute")
        self.assertEqual(self.app_window.focused_card.x_cols, ["X_Attribute"])

        # 3. Test story point capturing
        self.app_window.story_points.append({
            "name": "Point_1",
            "sheet": 0,
            "table": "Sales",
            "x_well": ["X_Attribute"],
            "y_well": ["Y_Metric"]
        })
        self.app_window.story_list.addItem("Point_1")
        # Playback story point
        self.app_window.story_list.setCurrentRow(0)
        self.app_window.play_story_point(self.app_window.story_list.currentItem())
        self.assertEqual(self.app_window.sheets_tab_widget.currentIndex(), 0)


if __name__ == "__main__":
    unittest.main()
