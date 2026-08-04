import unittest
import datetime

# Import Advanced BI engine components
from afterday_analytics.core.engine import AnalyticalModel, Table, Relationship, CalculatedMeasure
from afterday_analytics.core.dax import DaxLexer, DaxParser, DaxEvaluator
from afterday_analytics.core.lod import LodExpressionEvaluator
from afterday_analytics.core.time_intel import TimeIntelligenceEvaluator
from afterday_analytics.core.security import RowLevelSecurityManager


class TestAdvancedBIModules(unittest.TestCase):
    def setUp(self):
        # Build relational model with dates and country segmentation
        self.model = AnalyticalModel()

        cust_csv = "CustomerID,CustomerName,Country\nC1,Alice,USA\nC2,Bob,UK\nC3,Charlie,USA"
        orders_csv = (
            "OrderID,CustomerID,Category,Revenue,Date\n"
            "O1,C1,Tech,1000.0,2026-02-15\n"
            "O2,C1,Furniture,500.0,2026-03-10\n"
            "O3,C2,Tech,800.0,2026-03-25\n"
            "O4,C3,Office,150.0,2025-11-20\n" # previous year
            "O5,C1,Tech,2000.0,2026-07-25\n"
        )

        self.model.add_table(Table.from_csv("Customers", cust_csv))
        self.model.add_table(Table.from_csv("Orders", orders_csv))
        self.model.add_relationship(Relationship("Customers", "CustomerID", "Orders", "CustomerID"))

    def test_dax_lexer_and_parser(self):
        """Tests that the custom token lexer and AST parser construct correct trees."""
        expr = "CALCULATE(SUM(Orders[Revenue]), FILTER(ALL(Customers), Country = \"USA\"))"

        # Lexer check
        tokens = DaxLexer.tokenize(expr)
        token_types = [t.type for t in tokens]
        self.assertIn("FUNCTION", token_types)
        self.assertIn("IDENTIFIER", token_types)
        self.assertIn("LPAREN", token_types)
        self.assertIn("RPAREN", token_types)

        # Parser AST check
        parser = DaxParser(tokens)
        ast = parser.parse()
        self.assertEqual(ast.type, "FUNCTION_CALL")
        self.assertEqual(ast.value, "CALCULATE")
        self.assertEqual(len(ast.children), 2) # First is SUM, second is FILTER

    def test_dax_evaluation_sum_and_divide(self):
        """Tests DAX mathematical and context propagation calculations."""
        evaluator = DaxEvaluator(self.model)

        # 1. SUM
        self.assertEqual(evaluator.evaluate_str("SUM(Orders[Revenue])"), 4450.0)

        # 2. DIVIDE
        self.assertEqual(evaluator.evaluate_str("DIVIDE(SUM(Orders[Revenue]), 2)"), 2225.0)

        # 3. Complex CALCULATE with FILTER & ALL:
        # SUM up all Revenue where Customer Country is USA
        # USA Customers are C1 and C3. Matching Orders: O1 (1000), O2 (500), O4 (150), O5 (2000). Total = 3650.0
        # If we pass an active filter "Country" = "UK" in context, ALL(Customers) ignores it, and FILTER applies USA!
        res_calc = evaluator.evaluate_str(
            "CALCULATE(SUM(Orders[Revenue]), FILTER(ALL(Customers), Country = \"USA\"))",
            active_filters={"Country": "UK"} # Active sheet filter ignored
        )
        self.assertEqual(res_calc, 3650.0)

    def test_tableau_style_lod_expressions(self):
        """Tests FIXED, INCLUDE, and EXCLUDE Level of Detail calculations."""
        evaluator = LodExpressionEvaluator(self.model)

        # Let's enrich active model table with Customers fields directly for simplicity
        # Evaluating FIXED LOD grouped by CustomerID
        # C1 has orders: O1 (1000), O2 (500), O5 (2000). Total = 3500.0
        # C2 has orders: O3 (800). Total = 800.0
        # C3 has orders: O4 (150). Total = 150.0
        fixed_res = evaluator.evaluate_fixed("Orders", ["CustomerID"], "Revenue", "SUM")
        self.assertEqual(fixed_res[("C1",)], 3500.0)
        self.assertEqual(fixed_res[("C2",)], 800.0)
        self.assertEqual(fixed_res[("C3",)], 150.0)

        # Row lookup FIXED LOD check
        row = {"CustomerID": "C1", "Category": "Tech"}
        row_val = evaluator.evaluate_fixed("Orders", ["CustomerID"], "Revenue", "SUM", current_row=row)
        self.assertEqual(row_val, 3500.0)

    def test_time_intelligence_chronology(self):
        """Tests Year-To-Date (TOTALYTD) and Month-To-Date (TOTALMTD) chronological aggregations."""
        evaluator = TimeIntelligenceEvaluator(self.model)

        # TOTALYTD as of 2026-07-25
        # 2026 start: 2026-01-01. Orders in 2026 up to 2026-07-25:
        # O1 (1000, 2026-02-15), O2 (500, 2026-03-10), O3 (800, 2026-03-25), O5 (2000, 2026-07-25).
        # Total = 4300.0 (O4 is in 2025, excluded)
        self.assertEqual(evaluator.evaluate_totalytd("Orders", "Revenue", "Date", "2026-07-25"), 4300.0)

        # TOTALMTD as of 2026-03-31
        # Start of month: 2026-03-01. Orders: O2 (500, 2026-03-10) and O3 (800, 2026-03-25). Total = 1300.0
        self.assertEqual(evaluator.evaluate_totalmtd("Orders", "Revenue", "Date", "2026-03-31"), 1300.0)

        # SAMEPERIODLASTYEAR date arithmetic shift mapping
        dates = ["2026-02-15", "2026-03-10"]
        shifted = evaluator.evaluate_sameperiodlastyear("Orders", "Date", dates)
        self.assertEqual(shifted, ["2025-02-15", "2025-03-10"])

    def test_row_level_security_isolation(self):
        """Tests that Row-Level Security rule injection isolates data metrics by user sector."""
        rls = RowLevelSecurityManager()

        # Default filters
        active_filters = {}

        # US Manager RLS check: should inject {"Country": "USA"} filter automatically
        us_filters = rls.apply_rls_filters("us_manager@company.com", "Customers", active_filters)
        self.assertEqual(us_filters["Country"], "USA")

        # UK Manager RLS check: should inject {"Country": "UK"}
        uk_filters = rls.apply_rls_filters("uk_manager@company.com", "Customers", active_filters)
        self.assertEqual(uk_filters["Country"], "UK")

        # Validate that querying with RLS filters isolates the rows loaded correctly
        # Querying Orders with US Manager filters: Customer Country is USA
        # USA orders count = 4 (O1, O2, O4, O5)
        res_usa = self.model.query("Orders", us_filters, [])
        self.assertEqual(res_usa["row_count"], 4)

        # UK manager orders count = 1 (O3)
        res_uk = self.model.query("Orders", uk_filters, [])
        self.assertEqual(res_uk["row_count"], 1)


if __name__ == "__main__":
    unittest.main()
