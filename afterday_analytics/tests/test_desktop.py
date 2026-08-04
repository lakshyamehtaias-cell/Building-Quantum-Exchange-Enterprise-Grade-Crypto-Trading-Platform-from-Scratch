import unittest
import sys
from PySide6.QtWidgets import QApplication

# Import Desktop BI Suite Components
from afterday_analytics.desktop import AdvancedDesktopBIApplication, get_qapp

class TestIntegratedDesktopBI(unittest.TestCase):
    def setUp(self):
        # Headless QApplication instance initialization for PySide6 widgets trees verification
        self.app = get_qapp()
        self.window = AdvancedDesktopBIApplication()

    def test_desktop_initial_state_and_imports(self):
        """Verifies that the default datasets are successfully imported, roles set, and schemas classified."""
        # 1. Assert tables loaded
        self.assertIn("Customers", self.window.model.tables)
        self.assertIn("Orders", self.window.model.tables)

        # 2. Assert relationships established
        self.assertEqual(len(self.window.model.relationships), 1)

        # 3. Assert Power Query Engine initialized over Orders table
        self.assertIsNotNone(self.window.pq_engine)
        self.assertIn("Revenue", self.window.pq_engine.columns)

        # 4. Assert Schema role mappings
        self.assertEqual(self.window.modeling_mgr.get_schema_type(), "Star Schema")

    def test_power_query_editor_execution_logs(self):
        """Verifies that executing column split transformations logs steps in both engine and UI console."""
        # Split 'OrderID' or custom column
        self.window.trigger_power_query_split("Date", "-")

        # Verify split results in data prep history
        self.assertEqual(len(self.window.pq_engine.history), 1)
        self.assertEqual(self.window.pq_engine.history[0].action_name, "split_column")

        # Verify console log message printed
        console_text = self.window.console_output.toPlainText()
        self.assertIn("Executed Column Split on 'Date'", console_text)

    def test_ollama_local_ai_queries(self):
        """Verifies that submitting NLP questions to Ollama assistant triggers correct analytical code blocks."""
        # Submit query containing 'dax' and 'forecast' to check multiple modules trigger
        self.window.ai_input.setText("Explain trends, build a dax measure and find anomalies")
        self.window.on_ai_query_submitted()

        # Check console logs update
        output_text = self.window.ai_output_console.toPlainText()
        self.assertIn("AI Intent: TimeTrend", output_text)
        self.assertIn("[AI Extrapolated Forecast]", output_text)
        self.assertIn("[AI Outliers Detected]", output_text)
        self.assertIn("[AI Generated DAX]", output_text)

        # Submit another query for direct sales aggregates
        self.window.ai_input.setText("Show total sales by region")
        self.window.on_ai_query_submitted()
        output_text_2 = self.window.ai_output_console.toPlainText()
        self.assertIn("AI Intent: SumRevenue", output_text_2)
        self.assertIn("AI Grouping: Country", output_text_2)

    def test_export_and_packaging_integration(self):
        """Verifies that triggers for PDF exporting and .afterday packaging function seamlessly."""
        # 1. Test .afterday Packaging GCM encryption
        pkg_bytes = self.window.trigger_pack_package(password="SuperSecret!")
        self.assertTrue(pkg_bytes.startswith(b"AFTERDAY"))

        # 2. Test PDF exporting
        pdf_bytes = self.window.trigger_share_pdf()
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()
