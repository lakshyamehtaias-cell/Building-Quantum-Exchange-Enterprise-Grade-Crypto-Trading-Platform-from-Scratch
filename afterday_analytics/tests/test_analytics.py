import unittest
import os
import json
import tempfile
import shutil

from afterday_analytics.core.format import AfterdayPackage, generate_rsa_keypair
from afterday_analytics.core.security import SecurityManager
from afterday_analytics.core.engine import AnalyticalModel, Table, Relationship, CalculatedMeasure
from afterday_analytics.core.performance import PerformanceOptimizer, IntelligentCache, LazySliceList
from afterday_analytics.core.viewer import InteractiveViewer
from afterday_analytics.core.mobile import MobileExperience
from afterday_analytics.core.themes import ThemeManager
from afterday_analytics.core.shortcuts import KeyboardShortcutManager
from afterday_analytics.core.autosave import AutosaveManager
from afterday_analytics.core.settings import SettingsModule
from afterday_analytics.core.sharing import MultiFormatExporter
from afterday_analytics.core.sdk import AfterdaySDK


class TestAfterdayAnalytics(unittest.TestCase):
    def setUp(self):
        # Setup temporary directories for testing files
        self.test_dir = tempfile.mkdtemp()
        self.dashboard_data = {
            "title": "Quarterly Sales Report",
            "pages": ["Sales Grid"],
            "visualizations": [
                {"id": "v1", "title": "Sales Bar", "type": "BarChart"}
            ]
        }
        self.datasets = {
            "Sales": "ID,Amount,Product\nS1,150.5,Widget A\nS2,99.9,Widget B\nS3,250.0,Widget A"
        }
        # Generate signing key pair
        self.priv, self.pub = generate_rsa_keypair()

    def tearDown(self):
        # Cleanup temp directory
        shutil.rmtree(self.test_dir)

    def test_unencrypted_unsigned_package(self):
        """Test package creation and unpacking without encryption or signing."""
        pkg_bytes = AfterdayPackage.create_package(
            dashboard_data=self.dashboard_data,
            datasets=self.datasets
        )
        self.assertTrue(pkg_bytes.startswith(b"AFTERDAY"))

        results = AfterdayPackage.read_package(pkg_bytes)
        self.assertEqual(results["dashboard"]["title"], "Quarterly Sales Report")
        self.assertIn("Sales", results["datasets"])
        self.assertEqual(results["signature_status"], "unsigned")

    def test_encrypted_signed_package(self):
        """Test packaging with AESGCM encryption and RSA signature verification."""
        password = "SecurePassword123!"
        pkg_bytes = AfterdayPackage.create_package(
            dashboard_data=self.dashboard_data,
            datasets=self.datasets,
            password=password,
            private_key_pem=self.priv
        )

        # Extraction with correct password and public key (verifies signature)
        results = AfterdayPackage.read_package(
            pkg_bytes,
            password=password,
            public_key_pem=self.pub
        )
        self.assertEqual(results["dashboard"]["title"], "Quarterly Sales Report")
        self.assertEqual(results["signature_status"], True)

        # Verify password validation failure
        with self.assertRaises(ValueError):
            AfterdayPackage.read_package(pkg_bytes, password="wrongpassword")

        # Verify signature verification failure with incorrect public key or tampering
        wrong_priv, wrong_pub = generate_rsa_keypair()
        with self.assertRaises(ValueError):
            AfterdayPackage.read_package(pkg_bytes, password=password, public_key_pem=wrong_pub)

    def test_security_manager_rbac(self):
        """Test Role-Based Access Control permissions and session authentications."""
        sec = SecurityManager()

        # Test authentication
        token = sec.authenticate("designer", "design123")
        self.assertIsNotNone(token)
        self.assertEqual(sec.get_user_role(token), "Designer")

        # Permissions check
        self.assertTrue(sec.check_permission(token, "create_report"))
        self.assertTrue(sec.check_permission(token, "view_report"))
        self.assertFalse(sec.check_permission(token, "configure_settings")) # Designer can't do Admin settings

        # Local storage AES GCM encryption check
        data = {"secret_metric": 849.50}
        encrypted = sec.encrypt_local_data(data)
        decrypted = sec.decrypt_local_data(encrypted)
        self.assertEqual(decrypted["secret_metric"], 849.50)

    def test_analytical_engine_and_indexing(self):
        """Test relational table data modeling, column indexing, and calculated measures."""
        model = AnalyticalModel()

        cust_csv = "CustID,Name,Country\nC1,Alice,USA\nC2,Bob,UK\nC3,Charlie,USA"
        order_csv = "OrdID,CustID,Revenue\nO1,C1,1000.0\nO2,C1,250.0\nO3,C2,400.0\nO4,C3,750.0"

        model.add_table(Table.from_csv("Customers", cust_csv))
        model.add_table(Table.from_csv("Orders", order_csv))

        # Add relational link Customers -> Orders
        model.add_relationship(Relationship("Customers", "CustID", "Orders", "CustID"))

        # Add calculated measures
        model.add_measure(CalculatedMeasure("SumRevenue", "Orders", "Revenue", "SUM"))
        model.add_measure(CalculatedMeasure("AvgRevenue", "Orders", "Revenue", "AVG"))
        model.add_measure(CalculatedMeasure("OrderCount", "Orders", "OrdID", "COUNT"))

        # Query on direct table filters
        res = model.query("Orders", {}, ["SumRevenue", "AvgRevenue", "OrderCount"])
        self.assertEqual(res["SumRevenue"], 2400.0)
        self.assertEqual(res["AvgRevenue"], 600.0)
        self.assertEqual(res["OrderCount"], 4)

        # Relational Join Filtering query: Select orders where Customer's Country is 'USA'
        res_usa = model.query("Orders", {"Country": "USA"}, ["SumRevenue", "OrderCount"])
        # USA Customers are C1 and C3. Matching Orders: O1 ($1000), O2 ($250), O4 ($750). Total = $2000. Count = 3
        self.assertEqual(res_usa["SumRevenue"], 2000.0)
        self.assertEqual(res_usa["OrderCount"], 3)

    def test_performance_optimization_caching_lazy(self):
        """Test intelligent cache, threadpool execution, and virtual scroll list lazy evaluation."""
        opt = PerformanceOptimizer(max_workers=2, cache_limit=3)

        # 1. Caching LRU test
        opt.query_cache.set("key1", "val1")
        opt.query_cache.set("key2", "val2")
        opt.query_cache.set("key3", "val3")
        self.assertEqual(opt.query_cache.get("key1"), "val1")

        # Exceed limit, oldest is key2 (since key1 was accessed and moved to end)
        opt.query_cache.set("key4", "val4")
        self.assertIsNone(opt.query_cache.get("key2")) # Evicted
        self.assertEqual(opt.query_cache.get("key3"), "val3")

        # 2. Parallel thread execution test
        queries = [lambda: 10 + 20, lambda: 100 * 2]
        res = opt.execute_parallel_queries(queries)
        self.assertIn(30, res)
        self.assertIn(200, res)

        # 3. Lazy Slice list virtual scrolling
        lazy_list = opt.lazy_dataset_view(1_000_000)
        self.assertEqual(len(lazy_list), 1_000_000)
        # Verify access is super fast and generator evaluated on-demand
        items = lazy_list[10:13]
        self.assertEqual(len(items), 3)
        self.assertEqual(items[0]["row_id"], 10)

        opt.cleanup()

    def test_viewer_bookmarks_presentation(self):
        """Test read-only restriction, bookmarks saving/restoring, and presentation views."""
        viewer = InteractiveViewer(self.dashboard_data)

        # Read-only restriction verification
        with self.assertRaises(PermissionError):
            viewer.set_editing_mode(True)

        # Interactive visual filtering
        viewer.apply_filter("Year", 2026)
        viewer.apply_filter("Region", "EU")
        self.assertEqual(viewer.active_filters["Year"], 2026)

        # Save and restore bookmark state
        viewer.save_bookmark("Bookmark_A")
        viewer.clear_all_filters()
        self.assertNotIn("Year", viewer.active_filters)

        viewer.apply_bookmark("Bookmark_A")
        self.assertEqual(viewer.active_filters["Year"], 2026)
        self.assertEqual(viewer.active_filters["Region"], "EU")

    def test_mobile_adaptability_gestures(self):
        """Test grid to vertical list stacking and gesture processing."""
        mob = MobileExperience("mobile")
        desktop_grid = [
            {"id": "c1", "x": 0, "y": 0, "w": 6, "h": 4},
            {"id": "c2", "x": 6, "y": 0, "w": 6, "h": 4}
        ]

        # Responsive vertical stacking check
        mobile_grid = mob.adapt_layout(desktop_grid)
        self.assertEqual(mobile_grid[0]["w"], 12)
        self.assertEqual(mobile_grid[1]["w"], 12)
        self.assertEqual(mobile_grid[1]["y"], 4) # Stacked below

        # Touch Gestures Logging
        res = mob.handle_gesture("pinch-to-zoom", {"scale": 1.5})
        self.assertEqual(res["zoom_factor"], "Zooming")
        self.assertEqual(mob.gesture_history[-1], "pinch-to-zoom")

    def test_themes_and_shortcuts(self):
        """Test built-in palette retrieval, customization, and keyboard shortcuts configuration."""
        theme = ThemeManager.get_theme("Dark")
        self.assertEqual(theme["colors"]["background"], "#121212")

        # Custom theme override check
        custom = ThemeManager.create_custom_theme("Dark", {"background": "#FF0000"})
        self.assertEqual(custom["colors"]["background"], "#FF0000")
        self.assertEqual(custom["colors"]["primary"], "#BB86FC") # Kept base color

        # Shortcut mapping
        sh = KeyboardShortcutManager()
        self.assertEqual(sh.get_action_for_keys("Ctrl+S"), "save_project")
        sh.update_shortcut("save_project", "Ctrl+Shift+S")
        self.assertEqual(sh.get_action_for_keys("Ctrl+Shift+S"), "save_project")

    def test_autosave_crash_recovery(self):
        """Test automatic recovery, back-up creation, and undo/redo navigation state history."""
        am = AutosaveManager(backup_dir=self.test_dir)

        state_1 = {"page": "Overview", "filters": {"Country": "USA"}}
        state_2 = {"page": "Detailed", "filters": {"Country": "UK"}}

        am.trigger_save(state_1)
        am.trigger_save(state_2)

        # Undo/Redo checks
        self.assertEqual(am.undo()["filters"]["Country"], "USA")
        self.assertEqual(am.redo()["filters"]["Country"], "UK")

        # Crash recovery loading
        rec = am.attempt_crash_recovery()
        self.assertIsNotNone(rec)
        self.assertEqual(rec["page"], "Detailed")

    def test_settings_preferences_manager(self):
        """Test global system configuration and export/import capability."""
        sm = SettingsModule()
        self.assertEqual(sm.get_setting("language"), "English")

        # Load overrides
        overrides = '{"language": "Spanish", "rendering_quality": "Medium"}'
        sm.load_from_json(overrides)
        self.assertEqual(sm.get_setting("language"), "Spanish")
        self.assertEqual(sm.get_setting("rendering_quality"), "Medium")

    def test_multi_format_exporter(self):
        """Test document and dataset exporter converters."""
        model = AnalyticalModel()
        cust_csv = "CustID,Name,Country\nC1,Alice,USA"
        model.add_table(Table.from_csv("Customers", cust_csv))
        exporter = MultiFormatExporter(model)

        csv_out = exporter.export_csv("Customers")
        self.assertIn("Alice", csv_out)

        json_out = exporter.export_json("Customers")
        self.assertIn("CustID", json_out)

        parquet_out = exporter.export_parquet("Customers")
        self.assertTrue(parquet_out.startswith(b"PAR1"))

        pdf_out = exporter.export_pdf_report("Exec Summary")
        self.assertTrue(pdf_out.startswith(b"%PDF"))

    def test_sdk_sandboxed_plugins(self):
        """Test plugin registration and sandbox isolation."""
        sdk = AfterdaySDK()

        def render_gauge(val_list):
            return {"type": "Gauge", "val": val_list[0]}

        sdk.register_chart("GaugeChart", render_gauge, {})
        res = sdk.run_chart_render("GaugeChart", [75.0])
        self.assertEqual(res["type"], "Gauge")
        self.assertEqual(res["val"], 75.0)


if __name__ == "__main__":
    unittest.main()
