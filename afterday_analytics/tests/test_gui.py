import unittest
import sys
import json
from PySide6.QtWidgets import QApplication

# Import GUI components
from afterday_analytics.gui.main_window import AfterdayBIWindow
from afterday_analytics.gui.data_prep import PowerQueryEngine
from afterday_analytics.gui.modeling import DataModelingManager
from afterday_analytics.gui.visuals import InteractiveChartWidget
from afterday_analytics.gui.ai_panel import LocalAIAssistant

# Helper to ensure single QApplication instance is generated for GUI tests
_app = None
def get_qapp() -> QApplication:
    global _app
    if _app is None:
        _app = QApplication.instance() or QApplication([])
    return _app


class TestAfterdayGUIAndFeatures(unittest.TestCase):
    def setUp(self):
        # Initialize QApplication for programmatic PySide6 widget tree validation
        self.app = get_qapp()

    def test_pyside6_main_window_structure(self):
        """Programmatically instantiates the Main Window and asserts correct layout hierarchies."""
        window = AfterdayBIWindow()

        # 1. Assert Top Ribbon Tabs
        ribbon = window.ribbon
        self.assertEqual(ribbon.count(), 10)
        tabs = [ribbon.tabText(i) for i in range(ribbon.count())]
        expected_tabs = ["File", "Home", "Insert", "Model", "Transform", "Visualizations", "Dashboard", "Share", "Extensions", "Help"]
        self.assertEqual(tabs, expected_tabs)

        # 2. Assert Sidebars lists / elements
        self.assertGreater(window.data_sources_list.count(), 0)
        self.assertGreater(window.relationships_list.count(), 0)
        self.assertGreater(window.measures_list.count(), 0)

        # 3. Assert Right Sidebar Tabs
        self.assertEqual(window.right_sidebar.count(), 2)

        # 4. Assert Bottom Panel
        self.assertEqual(window.bottom_panel.count(), 3)

        # 5. Assert Status Bar messages
        status_text = window.status.currentMessage()
        self.assertIn("Rows loaded:", status_text)
        self.assertIn("Auto Save: Active", status_text)

        # 6. Test dynamic update of status bar metrics
        window.update_status_bar(rows=1500000, cpu=12.5, memory_mb=256.4, auto_save_active=False)
        updated_status = window.status.currentMessage()
        self.assertIn("Rows loaded: 1500000", updated_status)
        self.assertIn("CPU: 12.5%", updated_status)
        self.assertIn("Memory: 256.4MB", updated_status)
        self.assertIn("Auto Save: Off", updated_status)

    def test_power_query_editor_data_prep(self):
        """Tests the advanced Data Prep engine: splits, replaces, scripting, and undo/redo transforms."""
        columns = ["ID", "Name", "Total_Price"]
        rows = [
            [1, "Widget-A", 150.0],
            [2, "Widget-B", None],
            [3, "Widget-A", 250.0],
            [1, "Widget-A", 150.0], # Duplicate row
        ]

        engine = PowerQueryEngine(columns, rows)

        # Test 1: Column rename
        engine.rename_column("Total_Price", "Price")
        self.assertIn("Price", engine.columns)
        self.assertNotIn("Total_Price", engine.columns)

        # Test 2: Column split
        engine.split_column("Name", "-")
        self.assertIn("Name_Part1", engine.columns)
        self.assertIn("Name_Part2", engine.columns)
        self.assertEqual(engine.data_rows[0][1], "Widget")
        self.assertEqual(engine.data_rows[0][2], "A")

        # Test 3: Fill missing value
        # At this point, price is index 3 (ID:0, Part1:1, Part2:2, Price:3)
        engine.fill_missing("Price", 100.0)
        self.assertEqual(engine.data_rows[1][3], 100.0)

        # Test 4: Remove duplicates
        initial_length = len(engine.data_rows)
        engine.remove_duplicates("ID")
        self.assertLess(len(engine.data_rows), initial_length)

        # Test 5: Column Statistics & Quality Profiling
        profile = engine.get_column_profile("ID")
        self.assertEqual(profile["detected_type"], "Numeric")
        self.assertEqual(profile["null_count"], 0)
        self.assertEqual(profile["distinct_count"], 3) # Since it was deduped (unique IDs: 1, 2, 3)
        self.assertEqual(profile["quality_score_pct"], 100.0)

        # Test 6: Undo and Redo pipeline replaying
        self.assertEqual(len(engine.history), 4) # 4 steps recorded
        engine.undo_last_step() # Undoes remove_duplicates
        # Length of rows should be restored back to 4
        self.assertEqual(len(engine.data_rows), 4)
        self.assertEqual(len(engine.history), 3)

        engine.redo_last_step() # Redoes remove_duplicates
        self.assertEqual(len(engine.data_rows), 3)
        self.assertEqual(len(engine.history), 4)

    def test_data_modeling_relations_schemas(self):
        """Tests the relational modeler: schemas classification, roles, and calendars generation."""
        model = DataModelingManager()

        # Define table roles
        model.set_table_role("Sales_Fact", "Fact")
        model.set_table_role("Customers_Dim", "Dimension")
        model.set_table_role("Products_Dim", "Dimension")

        # Add relationships
        model.add_relationship("Customers_Dim", "CustID", "Sales_Fact", "CustomerID", "One-to-Many")
        model.add_relationship("Products_Dim", "ProdID", "Sales_Fact", "ProductID", "One-to-Many")

        # Should classify as Star Schema since dimensions connect directly to facts
        self.assertEqual(model.get_schema_type(), "Star Schema")

        # Introduce secondary dimension to dim relationship (Snowflake schema)
        model.set_table_role("Geography_Dim", "Dimension")
        model.add_relationship("Geography_Dim", "GeoID", "Customers_Dim", "GeoID", "One-to-Many")
        self.assertEqual(model.get_schema_type(), "Snowflake Schema")

        # Generate automatic date table calendar
        cal = model.generate_date_table(2026, 2026)
        self.assertEqual(len(cal["columns"]), 6)
        self.assertEqual(cal["rows"][0][0], "2026-01-01") # Start Date
        self.assertEqual(cal["rows"][-1][0], "2026-12-31") # End Date
        self.assertEqual(len(cal["rows"]), 365)

    def test_plotly_echarts_visual_widgets(self):
        """Tests Plotly declarative schemas and ECharts dynamic specification configurations."""
        widget = InteractiveChartWidget("chart_101", "Bar", "Revenue Performance")

        # Toggle animations
        self.assertTrue(widget.animations_enabled)
        widget.toggle_animation()
        self.assertFalse(widget.animations_enabled)

        # Plotly spec schema check
        plotly_spec = widget.get_plotly_spec(["Tech", "Office"], [1500.0, 450.0])
        self.assertEqual(plotly_spec["data"][0]["type"], "bar")
        self.assertEqual(plotly_spec["data"][0]["animate"], False)

        # ECharts specification check
        echarts_js = widget.get_echarts_spec(["Tech", "Office"], [1500.0, 450.0])
        spec_dict = json.loads(echarts_js)
        self.assertEqual(spec_dict["title"]["text"], "Revenue Performance")
        self.assertEqual(spec_dict["series"][0]["type"], "bar")

    def test_ai_assistant_nlp_anomaly_forecast(self):
        """Tests local Ollama LLM queries, SQL/DAX generators, anomalies detection and forecasts."""
        ai = LocalAIAssistant()

        # Natural language query parsing
        res = ai.ask_natural_language_query("Show total sales by region and country")
        self.assertEqual(res["detected_intent"], "SumRevenue")
        self.assertEqual(res["group_by"], "Country")
        self.assertEqual(res["suggested_visual"], "ChoroplethMap")

        # SQL / DAX / Python Generations
        dax = ai.generate_dax_expression("Total_Rev", "Calculate sum of revenue column")
        self.assertEqual(dax, "Total_Rev = SUM(Orders[Revenue])")

        sql = ai.generate_sql_script("Orders", "Category", "Amount")
        self.assertIn("SELECT Category", sql)
        self.assertIn("SUM(Amount)", sql)

        py_code = ai.generate_python_code("sales_df", "Quantity")
        self.assertIn("sales_df.copy()", py_code)

        # Outlier and Anomaly Discovery via z-score
        metrics = [10.0, 12.0, 11.0, 95.0, 11.5] # 95.0 is a clear outlier
        anomalies = ai.detect_anomalies_and_outliers(metrics)
        self.assertEqual(len(anomalies), 1)
        self.assertEqual(anomalies[0]["value"], 95.0)
        self.assertEqual(anomalies[0]["type"], "High Outlier")

        # Extrapolative forecasting
        history = [100.0, 110.0, 120.0, 130.0] # growing by +10 each step
        forecast = ai.generate_forecast(history, periods=3)
        self.assertEqual(forecast, [140.0, 150.0, 160.0])


if __name__ == "__main__":
    unittest.main()
