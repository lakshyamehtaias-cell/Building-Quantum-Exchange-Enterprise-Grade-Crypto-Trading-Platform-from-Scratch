import unittest
import tkinter as tk
from dashboard import DashboardApp, DropZoneBox, DropZoneBox as CustomDropZoneBox
import os
import csv
import openpyxl

class TestDashboardStudio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # We run under Xvfb/offscreen to ensure Tkinter can initialize
        pass

    def setUp(self):
        # Override urllib.request.urlopen to avoid any real network hangs during testing
        import urllib.request
        self.original_urlopen = urllib.request.urlopen
        def mock_urlopen(*args, **kwargs):
            raise Exception("Force Offline Fallback for Testing")
        urllib.request.urlopen = mock_urlopen

        # Mock messagebox showinfo and showerror to prevent headless hangs on modal dialogs
        from tkinter import messagebox
        self.original_showinfo = messagebox.showinfo
        self.original_showerror = messagebox.showerror
        messagebox.showinfo = lambda *args, **kwargs: "ok"
        messagebox.showerror = lambda *args, **kwargs: "ok"

        self.app = DashboardApp()
        self.app.update()

    def tearDown(self):
        import urllib.request
        urllib.request.urlopen = self.original_urlopen

        from tkinter import messagebox
        messagebox.showinfo = self.original_showinfo
        messagebox.showerror = self.original_showerror

        self.app.quit()
        self.app.destroy()

    def test_empty_startup_state(self):
        """Test that the application defaults to an empty dataset and prompts on startup."""
        self.assertEqual(len(self.app.loaded_data), 0)
        self.assertEqual(self.app.filename_loaded, "")
        self.assertEqual(self.app.selected_x, "")
        self.assertEqual(self.app.selected_y, "")

    def test_csv_import_and_categorization(self):
        """Test importing CSV and dynamic column parsing."""
        temp_csv = "temp_test_data.csv"
        headers = ["Advocate Name", "Priority", "Hearing Duration (Days)", "Total Cases"]
        rows = [
            ["Ramesh Chandra", "High", "120", "5"],
            ["Meera Sen", "Medium", "80", "12"],
            ["Anirudh Roy", "Low", "340", "20"]
        ]
        with open(temp_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows(rows)

        try:
            self.app._load_file_path(temp_csv)
            self.app.update()

            self.assertEqual(len(self.app.loaded_data), 3)
            self.assertEqual(self.app.filename_loaded, temp_csv)
            self.assertIn("Advocate Name", self.app.categorical_cols)
            self.assertIn("Priority", self.app.categorical_cols)
            self.assertIn("Hearing Duration (Days)", self.app.numeric_cols)
            self.assertIn("Total Cases", self.app.numeric_cols)
        finally:
            if os.path.exists(temp_csv):
                os.remove(temp_csv)

    def test_excel_import(self):
        """Test importing Excel sheet using openpyxl."""
        temp_xlsx = "temp_test_data.xlsx"
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "TestSheet"
        ws.append(["Advocate Name", "Hearing Duration (Days)"])
        ws.append(["Ramesh Chandra", "120"])
        ws.append(["Meera Sen", "80"])
        wb.save(temp_xlsx)

        try:
            self.app._load_file_path(temp_xlsx)
            self.app.update()

            self.assertEqual(len(self.app.loaded_data), 2)
            self.assertIn("Advocate Name", self.app.categorical_cols)
            self.assertIn("Hearing Duration (Days)", self.app.numeric_cols)
        finally:
            if os.path.exists(temp_xlsx):
                os.remove(temp_xlsx)

    def test_search_keyup_filtering(self):
        """Test sidebar search box keyup filtering of treeview node elements."""
        self.app.categorical_cols = ["Advocate Name", "Priority"]
        self.app.numeric_cols = ["Total Cases", "Hearing Duration (Days)"]

        self.app.search_entry.delete(0, tk.END)
        self.app.search_entry.insert(0, "Priority")
        self.app._on_search_keyup()
        self.app.update()

        # Retrieve tree children
        children = self.app.fields_tree.get_children()
        cat_children = self.app.fields_tree.get_children(children[0])
        cat_texts = [self.app.fields_tree.item(c, "text").strip() for c in cat_children]

        self.assertTrue(any("Priority" in text for text in cat_texts))
        self.assertFalse(any("Advocate Name" in text for text in cat_texts))

    def test_interactive_field_assignment_and_clearing(self):
        """Test assigning variables to dropzones and clearing them."""
        self.app.categorical_cols = ["Case Type"]
        self.app.numeric_cols = ["Total Cases"]

        # Test Assignment
        self.app._assign_field("X", "Case Type")
        self.assertEqual(self.app.selected_x, "Case Type")

        self.app._assign_field("Y", "Total Cases")
        self.assertEqual(self.app.selected_y, "Total Cases")

        # Test Clearing
        self.app._clear_x()
        self.assertEqual(self.app.selected_x, "")

        self.app._clear_y()
        self.assertEqual(self.app.selected_y, "")

    def test_chart_type_switching_and_properties(self):
        """Test canvas chart gallery switches and visual properties modification."""
        self.app._on_chart_type_selected("Pie")
        self.assertEqual(self.app.current_chart_type, "Pie")

        # Palette switcher
        self.app.palette_combo.set("Emerald Forest")
        self.app._on_palette_changed()
        # Emerald Forest starts with emerald green
        self.assertEqual(self.app.current_theme[0], "#047857")

        # Show Labels toggle
        self.app.label_var.set(False)
        self.app._on_label_toggle_changed()
        self.assertFalse(self.app.show_data_labels)

    def test_ai_insights_generation(self):
        """Test that automated analytical insights are calculated."""
        self.app.loaded_data = [
            {"Current Stage": "Arguments", "Priority": "High", "Hearing Duration (Days)": "100"},
            {"Current Stage": "Arguments", "Priority": "Low", "Hearing Duration (Days)": "200"}
        ]
        self.app.filename_loaded = "TestPort.csv"
        self.app._render_ai_insights_tab()

        content = self.app.insights_text.get("1.0", tk.END)
        self.assertIn("STAGE", content.upper())
        self.assertIn("PRIORITY", content.upper())

    def test_microservice_sync_fallback(self):
        """Test Go Matching Engine and Quantum Security synchronization fallback routines."""
        # Test Go Matching Engine trade sync fallback
        self.app._on_sync_matching_engine_trades()
        self.app.update()
        self.assertTrue(len(self.app.loaded_data) > 0)
        self.assertIn("Execution Speed (ms)", self.app.numeric_cols)

        # Test Post-Quantum Security signature sync fallback
        self.app._on_sync_quantum_security()
        self.app.update()
        self.assertTrue(len(self.app.loaded_data) > 0)
        self.assertIn("Hash Duration (us)", self.app.numeric_cols)


if __name__ == "__main__":
    unittest.main()
