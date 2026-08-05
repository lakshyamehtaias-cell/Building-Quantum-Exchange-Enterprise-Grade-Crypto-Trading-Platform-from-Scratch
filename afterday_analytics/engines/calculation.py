"""
Calculation engine for DAX-like expressions.
"""

import math
from typing import List, Dict, Any


class CalculationEngine:
    """Simple DAX-like expression engine for calculated columns and measures."""

    def __init__(self, data: List[Dict[str, Any]]):
        self.data = data
        self.functions = {
            'SUM': lambda col: sum(self._get_numeric_values(col)),
            'AVERAGE': lambda col: sum(self._get_numeric_values(col)) / max(1, len(self._get_numeric_values(col))),
            'COUNT': lambda col: len([x for x in self._get_values(col) if x]),
            'COUNTDISTINCT': lambda col: len(set([str(x) for x in self._get_values(col) if x])),
            'MIN': lambda col: min(self._get_numeric_values(col)) if self._get_numeric_values(col) else 0,
            'MAX': lambda col: max(self._get_numeric_values(col)) if self._get_numeric_values(col) else 0,
            'MEDIAN': lambda col: self._median(self._get_numeric_values(col)),
            'STDEV': lambda col: self._stdev(self._get_numeric_values(col)),
            'VAR': lambda col: self._variance(self._get_numeric_values(col)),
            'FIRST': lambda col: self._get_values(col)[0] if self._get_values(col) else None,
            'LAST': lambda col: self._get_values(col)[-1] if self._get_values(col) else None,
        }

    def _get_values(self, col: str) -> List[Any]:
        return [r.get(col, '') for r in self.data]

    def _get_numeric_values(self, col: str) -> List[float]:
        vals = []
        for r in self.data:
            try:
                v = float(str(r.get(col, 0)).replace(',', '').replace('$', '').strip())
                vals.append(v)
            except (ValueError, TypeError):
                pass
        return vals

    def _median(self, vals: List[float]) -> float:
        if not vals:
            return 0
        sorted_vals = sorted(vals)
        n = len(sorted_vals)
        if n % 2 == 0:
            return (sorted_vals[n//2 - 1] + sorted_vals[n//2]) / 2
        return sorted_vals[n//2]

    def _stdev(self, vals: List[float]) -> float:
        if len(vals) < 2:
            return 0
        mean = sum(vals) / len(vals)
        variance = sum((x - mean) ** 2 for x in vals) / (len(vals) - 1)
        return math.sqrt(variance)

    def _variance(self, vals: List[float]) -> float:
        if len(vals) < 2:
            return 0
        mean = sum(vals) / len(vals)
        return sum((x - mean) ** 2 for x in vals) / (len(vals) - 1)

    def evaluate(self, expression: str) -> Any:
        """Evaluate a DAX-like expression."""
        expr = expression.strip()

        # Handle function calls: FUNCTION(column)
        for func_name, func in self.functions.items():
            if expr.upper().startswith(func_name):
                open_paren = expr.find('(')
                close_paren = expr.rfind(')')
                if open_paren != -1 and close_paren != -1:
                    col = expr[open_paren+1:close_paren].strip().strip('"\'')
                    try:
                        return func(col)
                    except Exception:
                        return None

        # Handle arithmetic expressions
        for op in ['+', '-', '*', '/']:
            if op in expr:
                parts = expr.split(op)
                left = self.evaluate(parts[0].strip())
                right = self.evaluate(parts[1].strip())
                if left is not None and right is not None:
                    if op == '+': return left + right
                    elif op == '-': return left - right
                    elif op == '*': return left * right
                    elif op == '/': return left / right if right != 0 else 0

        try:
            return float(expr)
        except ValueError:
            pass

        for r in self.data:
            if expr in r:
                return r[expr]

        return None