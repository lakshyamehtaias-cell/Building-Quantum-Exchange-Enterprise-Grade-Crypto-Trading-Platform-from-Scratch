import re
from typing import List, Dict, Any, Optional, Tuple

class DaxToken:
    """Represents a lexical token in a DAX expression."""
    def __init__(self, type_: str, value: str):
        self.type = type_  # FUNCTION, IDENTIFIER, NUMBER, STRING, OPERATOR, LPAREN, RPAREN, COMMA
        self.value = value

    def __repr__(self):
        return f"DaxToken({self.type}, '{self.value}')"


class DaxLexer:
    """Lexer that converts DAX expression string into tokens."""
    TOKEN_REGEX = [
        (r'\b(CALCULATE|FILTER|ALL|SUM|DIVIDE|AVERAGE)\b', 'FUNCTION'),
        (r'[a-zA-Z_][a-zA-Z0-9_]*\[[a-zA-Z0-9_ ]+\]', 'IDENTIFIER'), # e.g. Orders[Revenue]
        (r'[a-zA-Z_][a-zA-Z0-9_]*', 'NAME'),                       # e.g. Customers
        (r'\d+(\.\d+)?', 'NUMBER'),
        (r'"[^"]*"', 'STRING'),
        (r'[=\+\-\*/><]+', 'OPERATOR'),
        (r'\(', 'LPAREN'),
        (r'\)', 'RPAREN'),
        (r',', 'COMMA'),
        (r'\s+', 'SKIP'),
    ]

    @classmethod
    def tokenize(cls, expression: str) -> List[DaxToken]:
        tokens = []
        pos = 0
        while pos < len(expression):
            match_found = False
            for regex, token_type in cls.TOKEN_REGEX:
                pattern = re.compile(regex, re.IGNORECASE)
                match = pattern.match(expression, pos)
                if match:
                    text = match.group(0)
                    if token_type != 'SKIP':
                        # Convert name tokens to generic identifier if needed
                        if token_type == 'NAME':
                            tokens.append(DaxToken('IDENTIFIER', text))
                        else:
                            tokens.append(DaxToken(token_type, text))
                    pos = match.end()
                    match_found = True
                    break
            if not match_found:
                # If character cannot be lexed, skip it
                pos += 1
        return tokens


class DaxNode:
    """Syntax tree node for parsed DAX expressions."""
    def __init__(self, type_: str, value: str, children: Optional[List['DaxNode']] = None):
        self.type = type_  # FUNCTION_CALL, LITERAL, IDENTIFIER, OPERATION
        self.value = value
        self.children = children or []

    def __repr__(self):
        return f"DaxNode({self.type}, '{self.value}', {self.children})"


class DaxParser:
    """Parses list of tokens into an AST (Abstract Syntax Tree)."""
    def __init__(self, tokens: List[DaxToken]):
        self.tokens = tokens
        self.pos = 0

    def peek(self) -> Optional[DaxToken]:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None

    def consume(self, expected_type: Optional[str] = None) -> DaxToken:
        token = self.peek()
        if not token:
            raise SyntaxError("Unexpected end of expression.")
        if expected_type and token.type != expected_type:
            raise SyntaxError(f"Expected token {expected_type}, got {token.type}.")
        self.pos += 1
        return token

    def parse(self) -> DaxNode:
        node = self.parse_expression()
        if self.peek():
            raise SyntaxError(f"Unexpected trailing tokens: {self.peek()}")
        return node

    def parse_expression(self) -> DaxNode:
        token = self.peek()
        if not token:
            raise SyntaxError("Empty expression")

        if token.type == 'FUNCTION':
            return self.parse_function_call()
        elif token.type in ['NUMBER', 'STRING']:
            self.consume()
            return DaxNode('LITERAL', token.value)
        elif token.type == 'IDENTIFIER':
            self.consume()
            # Check if followed by an operator for assignment or comparison
            if self.peek() and self.peek().type == 'OPERATOR':
                op = self.consume('OPERATOR')
                right = self.parse_expression()
                return DaxNode('OPERATION', op.value, [DaxNode('IDENTIFIER', token.value), right])
            return DaxNode('IDENTIFIER', token.value)
        else:
            raise SyntaxError(f"Unexpected token in expression: {token}")

    def parse_function_call(self) -> DaxNode:
        func_token = self.consume('FUNCTION')
        self.consume('LPAREN')
        args = []
        if self.peek() and self.peek().type != 'RPAREN':
            args.append(self.parse_expression())
            while self.peek() and self.peek().type == 'COMMA':
                self.consume('COMMA')
                args.append(self.parse_expression())
        self.consume('RPAREN')
        return DaxNode('FUNCTION_CALL', func_token.value.upper(), args)


class DaxEvaluator:
    """
    Evaluates parsed DAX AST expressions on an AnalyticalModel.
    Implements Power BI context propagation and calculations.
    """
    def __init__(self, model: Any):
        self.model = model

    def evaluate_str(self, expression: str, active_filters: Optional[Dict[str, Any]] = None) -> Any:
        tokens = DaxLexer.tokenize(expression)
        parser = DaxParser(tokens)
        ast = parser.parse()
        return self.evaluate_node(ast, active_filters or {})

    def evaluate_node(self, node: DaxNode, filters: Dict[str, Any]) -> Any:
        if node.type == 'LITERAL':
            # strip quotes if string literal
            val = node.value
            if val.startswith('"') and val.endswith('"'):
                return val[1:-1]
            try:
                if "." in val:
                    return float(val)
                return int(val)
            except ValueError:
                return val

        elif node.type == 'IDENTIFIER':
            # Return value/series or identifier name depending on parent
            return node.value

        elif node.type == 'FUNCTION_CALL':
            func = node.value
            if func == "SUM":
                ident = node.children[0].value # e.g. Orders[Revenue]
                t_name, col_name = self._parse_identifier(ident)
                table = self.model.tables[t_name]
                # Filter rows according to filters
                res = self.model.query(t_name, filters, [])
                vals = table.get_column_values(col_name, res.get("row_indices"))
                numeric_vals = [v for v in vals if isinstance(v, (int, float))]
                return sum(numeric_vals)

            elif func == "AVERAGE":
                ident = node.children[0].value
                t_name, col_name = self._parse_identifier(ident)
                table = self.model.tables[t_name]
                res = self.model.query(t_name, filters, [])
                vals = table.get_column_values(col_name, res.get("row_indices"))
                num_vals = [v for v in vals if isinstance(v, (int, float))]
                return sum(num_vals) / len(num_vals) if num_vals else 0.0

            elif func == "DIVIDE":
                num = self.evaluate_node(node.children[0], filters)
                denom = self.evaluate_node(node.children[1], filters)
                # Unwrap list sums
                if isinstance(num, list): num = sum(num)
                if isinstance(denom, list): denom = sum(denom)
                return num / denom if denom != 0 else 0.0

            elif func == "ALL":
                # Clear all active filters for the table
                ident = node.children[0].value
                t_name, _ = self._parse_identifier(ident) if "[" in ident else (ident, None)
                cleared_filters = {k: v for k, v in filters.items() if k not in self.model.tables[t_name].col_indices}
                return ("ALL", t_name, cleared_filters)

            elif func == "FILTER":
                tbl_node = node.children[0]
                cond_node = node.children[1] # e.g. Country = "USA"

                if tbl_node.type == 'FUNCTION_CALL':
                    mod = self.evaluate_node(tbl_node, filters)
                    tbl_name = mod[1]
                    base_filters = mod[2]
                else:
                    tbl_name = tbl_node.value
                    base_filters = filters.copy()

                # Evaluate condition
                col_ident = cond_node.children[0].value # e.g. Customers[Country] or Country
                _, col_name = self._parse_identifier(col_ident) if "[" in col_ident else (tbl_name, col_ident)
                target_val = self.evaluate_node(cond_node.children[1], filters)

                new_filters = base_filters.copy()
                new_filters[col_name] = target_val
                return ("FILTER", tbl_name, new_filters)

            elif func == "CALCULATE":
                # Propagate context modifiers (ALL, FILTER)
                sub_filters = filters.copy()
                for modifier_node in node.children[1:]:
                    modifier = self.evaluate_node(modifier_node, filters)
                    if isinstance(modifier, tuple):
                        mod_type, tbl_name, mod_filters = modifier
                        if mod_type == "ALL":
                            # Retain only non-table filters
                            sub_filters = mod_filters
                        elif mod_type == "FILTER":
                            sub_filters.update(mod_filters)

                # Evaluate primary expression under modified context
                val = self.evaluate_node(node.children[0], sub_filters)
                if isinstance(val, list):
                    return sum(val)
                return val

        return None

    def _parse_identifier(self, identifier: str) -> Tuple[str, str]:
        # Parse Orders[Revenue] into ("Orders", "Revenue")
        match = re.match(r'([a-zA-Z_][a-zA-Z0-9_]*)\[([a-zA-Z0-9_ ]+)\]', identifier)
        if match:
            return match.group(1), match.group(2)
        return "", identifier
