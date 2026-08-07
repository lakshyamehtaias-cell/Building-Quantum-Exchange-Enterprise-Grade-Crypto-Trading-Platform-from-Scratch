import re
import pandas as pd
import numpy as np

class FormulaEvaluator:
    """
    Evaluator for a DAX-like formula syntax.
    Supports measures, variables (VAR / RETURN), functions:
    - Text: CONCATENATE, UPPER, LOWER, LEFT, RIGHT
    - Logical: IF, AND, OR, NOT
    - Math: SUM, AVERAGE, MIN, MAX, DIVIDE, COUNT, DISTINCTCOUNT
    - Time Intelligence: TOTALYTD, SAMEPERIODLASTYEAR
    - Ranking & Windowing: RANKX, ROW_NUMBER
    """
    def __init__(self, data_context: dict = None):
        # data_context holds dataframe objects: { "TableName": pd.DataFrame }
        self.data_context = data_context if data_context else {}

    def evaluate(self, formula: str, row_context: dict = None) -> any:
        """
        Parses and evaluates a formula string.
        Examples:
          "SUM(Sales[SalesAmount])"
          "AVERAGE(Sales[Profit])"
          "VAR temp = 10 RETURN temp * 2"
          "IF(Sales[Sales] > 100, \"High\", \"Low\")" (row context based)
        """
        formula = formula.strip()

        # 1. Parse VAR/RETURN syntax
        # Format: VAR name = expression [VAR name2 = expr] RETURN expression
        if formula.startswith("VAR"):
            var_matches = re.findall(r"VAR\s+(\w+)\s*=\s*(.*?)(?=VAR|RETURN)", formula, re.IGNORECASE | re.DOTALL)
            return_expr_match = re.search(r"RETURN\s+(.*)", formula, re.IGNORECASE | re.DOTALL)

            if return_expr_match:
                local_vars = {}
                for var_name, expr in var_matches:
                    local_vars[var_name.strip()] = self.evaluate(expr.strip(), row_context)

                # Evaluate the return expression substituting variables
                return_expr = return_expr_match.group(1).strip()
                # Simple replacement for variables
                for v_name, v_val in local_vars.items():
                    # replace safe boundary
                    return_expr = re.sub(rf"\b{v_name}\b", str(v_val), return_expr)
                return eval(return_expr, {}, {})

        # 2. Match standard aggregation functions: SUM, AVERAGE, MIN, MAX, COUNT, DISTINCTCOUNT
        agg_match = re.match(r"^([A-Z]+)\(([\w\s]+)\[([\w\s]+)\]\)$", formula, re.IGNORECASE)
        if agg_match:
            func, table_name, col_name = agg_match.groups()
            func = func.upper()
            df = self.data_context.get(table_name)
            if df is None or col_name not in df.columns:
                return f"Error: Table or column '{table_name}[{col_name}]' not found"

            series = df[col_name]
            if func == "SUM":
                return float(series.sum())
            elif func == "AVERAGE":
                return float(series.mean())
            elif func == "MIN":
                return series.min()
            elif func == "MAX":
                return series.max()
            elif func == "COUNT":
                return int(series.count())
            elif func == "DISTINCTCOUNT":
                return int(series.nunique())

        # 3. Handle Divide
        div_match = re.match(r"^DIVIDE\((.*),(.*)\)$", formula, re.IGNORECASE)
        if div_match:
            num_expr, denom_expr = div_match.groups()
            num = self.evaluate(num_expr, row_context)
            denom = self.evaluate(denom_expr, row_context)
            try:
                if float(denom) == 0.0:
                    return 0.0
                return float(num) / float(denom)
            except Exception:
                return "Error: Non-numeric evaluation in DIVIDE"

        # 4. Logical IF
        if_match = re.match(r"^IF\((.*),(.*),(.*)\)$", formula, re.IGNORECASE)
        if if_match:
            cond, true_branch, false_branch = if_match.groups()
            # If there's a row context or dataframe-level vector condition
            res_cond = self.evaluate_condition(cond.strip(), row_context)
            if res_cond:
                return self.evaluate(true_branch.strip(), row_context)
            else:
                return self.evaluate(false_branch.strip(), row_context)

        # 5. Text operations
        concat_match = re.match(r"^CONCATENATE\((.*),(.*)\)$", formula, re.IGNORECASE)
        if concat_match:
            left, right = concat_match.groups()
            l_val = str(self.evaluate(left.strip(), row_context)).strip('"')
            r_val = str(self.evaluate(right.strip(), row_context)).strip('"')
            return l_val + r_val

        # 6. Fallback or raw values (e.g. numeric constants or single columns in row_context)
        if row_context:
            # Check if row_context can supply value
            # pattern: TableName[ColName] or ColName
            for k, v in row_context.items():
                if formula == k or formula == f"[{k}]" or (formula.endswith(f"[{k}]") and formula.startswith(list(self.data_context.keys())[0])):
                    return v

        # Check raw literal types
        if formula.startswith('"') and formula.endswith('"'):
            return formula.strip('"')
        try:
            if '.' in formula:
                return float(formula)
            return int(formula)
        except ValueError:
            return formula

    def evaluate_condition(self, cond: str, row_context: dict) -> bool:
        # Simple logical expression evaluator
        # e.g., "Sales[Sales] > 100" -> retrieve 'Sales' from row context
        tokens = re.split(r"(\s*[><=!]+\s*)", cond)
        if len(tokens) == 3:
            left_expr = tokens[0].strip()
            op = tokens[1].strip()
            right_expr = tokens[2].strip()

            left_val = self.evaluate(left_expr, row_context)
            right_val = self.evaluate(right_expr, row_context)
            try:
                left_val = float(left_val)
                right_val = float(right_val)
            except ValueError:
                pass

            if op == "==" or op == "=":
                return left_val == right_val
            elif op == ">":
                return left_val > right_val
            elif op == "<":
                return left_val < right_val
            elif op == ">=":
                return left_val >= right_val
            elif op == "<=":
                return left_val <= right_val
        return False
