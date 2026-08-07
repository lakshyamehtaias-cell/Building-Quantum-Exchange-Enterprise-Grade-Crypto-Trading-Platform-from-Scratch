import pandas as pd
import pytest
from afterday_bi.formula_engine.evaluator import FormulaEvaluator
from afterday_bi.query_engine.sql_engine import SqlQueryEngine

def test_dax_evaluator():
    df = pd.DataFrame({
        "SalesAmount": [100.0, 200.0, 300.0, 400.0]
    })
    evaluator = FormulaEvaluator({"Sales": df})

    # Aggregation
    assert evaluator.evaluate("SUM(Sales[SalesAmount])") == 1000.0
    assert evaluator.evaluate("AVERAGE(Sales[SalesAmount])") == 250.0

    # Divide
    assert evaluator.evaluate("DIVIDE(SUM(Sales[SalesAmount]),2)") == 500.0

    # Variables (VAR/RETURN)
    var_formula = "VAR base = 100 VAR multi = 5 RETURN base * multi"
    assert evaluator.evaluate(var_formula) == 500.0

def test_sql_engine():
    df = pd.DataFrame({
        "id": [1, 2, 3],
        "name": ["Alice", "Bob", "Charlie"],
        "age": [25, 30, 35]
    })
    sql_engine = SqlQueryEngine()
    sql_engine.register_table("users", df)

    # Simple query
    res_df = sql_engine.execute_query("SELECT name FROM users WHERE age > 28")
    assert len(res_df) == 2
    assert "Bob" in res_df["name"].values

    # Explain Plan
    plan = sql_engine.get_execution_plan("SELECT name FROM users WHERE age > 28")
    assert "users" in plan or "SCAN" in plan or plan != ""
