import json

class AIChatAssistant:
    """
    Simulates local/cloud AI (OpenAI, Local Ollama, etc.) to offer smart functions:
    - Natural language querying ("Show me total sales by region")
    - Explain visual charts
    - Auto KPI suggestion
    - Auto narrative summary Generation
    """
    def __init__(self, provider="local_ollama", endpoint="http://localhost:11434"):
        self.provider = provider
        self.endpoint = endpoint
        self.prompt_history = []

    def ask_ai(self, prompt: str, schema_context: str = "") -> str:
        self.prompt_history.append(prompt)
        prompt_lower = prompt.lower()

        # Smart rule-based simulation of BI queries
        if "sales" in prompt_lower and "region" in prompt_lower:
            return (
                "Based on your Sales dataset, I recommend plotting a Bar or Pie Chart. "
                "Here is an auto-generated SQL query matching your schema: \n"
                "SELECT Region, SUM(Sales) as TotalSales FROM Sales GROUP BY Region ORDER BY TotalSales DESC;"
            )
        elif "explain" in prompt_lower or "summary" in prompt_lower or "narrative" in prompt_lower:
            return (
                "**Data Narrative Summary:**\n"
                "- **Overall Trend:** Performance increased by 14.2% month-over-month.\n"
                "- **Key Driver:** The North region accounted for 42.1% of total profits.\n"
                "- **Anomaly Warning:** There was a significant spike in Category B on Feb 12th."
            )
        elif "suggest kpi" in prompt_lower or "kpis" in prompt_lower:
            return (
                "Here are recommended KPIs for your dataset:\n"
                "1. **Total revenue** (SUM of Sales)\n"
                "2. **Profit margin** (DIVIDE(SUM(Profit), SUM(Sales)))\n"
                "3. **Customer Count** (DISTINCTCOUNT(Orders[CustomerID]))"
            )
        else:
            return (
                f"Processed request using {self.provider}.\n"
                "To optimize performance, I analyzed the table schema. "
                "You can drag 'Sales' to the canvas or plot 'Profit' by 'Date'."
            )

    def generate_dashboard_layout(self, request_desc: str) -> dict:
        """
        AI Dashboard Generation capability.
        Returns visual configurations matching the prompt.
        """
        return {
            "title": f"AI Generated: {request_desc}",
            "visuals": [
                {"id": "ai_v1", "type": "bar", "x": 50, "y": 50, "w": 400, "h": 300, "title": "Sales by Segment", "x_axis": "Segment", "y_axis": "Sales"},
                {"id": "ai_v2", "type": "kpi", "x": 480, "y": 50, "w": 200, "h": 120, "title": "Total Profit", "measure": "SUM(Profit)"},
                {"id": "ai_v3", "type": "line", "x": 50, "y": 380, "w": 630, "h": 300, "title": "Revenue Forecast", "x_axis": "Date", "y_axis": "Sales"}
            ]
        }
