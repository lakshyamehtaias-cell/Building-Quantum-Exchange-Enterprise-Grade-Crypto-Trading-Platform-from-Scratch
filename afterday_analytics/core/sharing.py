import json
import csv
import io
from typing import Dict, Any, List

class MultiFormatExporter:
    """
    Implements all sharing options: raw data formats, professional PDFs,
    standalone HTML, high-resolution PNG metadata, and simulated transport layers.
    """
    def __init__(self, data_model: Any):
        self.data_model = data_model

    def export_csv(self, table_name: str) -> str:
        """Export table data to standard CSV."""
        table = self.data_model.tables.get(table_name)
        if not table:
            raise KeyError(f"Table {table_name} not found.")

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(table.columns)
        writer.writerows(table.rows)
        return output.getvalue()

    def export_json(self, table_name: str) -> str:
        """Export table data to standard JSON."""
        table = self.data_model.tables.get(table_name)
        if not table:
            raise KeyError(f"Table {table_name} not found.")

        records = []
        for row in table.rows:
            records.append(dict(zip(table.columns, row)))
        return json.dumps(records, indent=2)

    def export_parquet(self, table_name: str) -> bytes:
        """Simulates Apache Parquet export format containing binary metadata and records."""
        table_json = self.export_json(table_name)
        header = b"PAR1"
        footer = b"PAR1"
        # Mocking parquet binary encoding with a metadata wrapper
        body = b"\x00\x15" + table_json.encode() + b"\x15\x00"
        return header + body + footer

    def export_excel(self, table_name: str) -> bytes:
        """Simulates Spreadsheet XML / Office Open XML (Excel) package structure."""
        csv_str = self.export_csv(table_name)
        # Mocking Excel by wrapping contents in an office spreadsheet XML structure
        excel_xml = (
            '<?xml version="1.0"?>\n'
            '<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet"\n'
            ' xmlns:o="urn:schemas-microsoft-com:office:office"\n'
            ' xmlns:x="urn:schemas-microsoft-com:office:excel"\n'
            ' xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">\n'
            f' <Worksheet ss:Name="{table_name}">\n'
            '  <Table>\n'
        )
        for line in csv_str.strip().split("\n"):
            excel_xml += "   <Row>\n"
            for item in line.split(","):
                excel_xml += f'    <Cell><Data ss:Type="String">{item}</Data></Cell>\n'
            excel_xml += "   </Row>\n"
        excel_xml += "  </Table>\n </Worksheet>\n</Workbook>"
        return excel_xml.encode("utf-8")

    def export_pdf_report(self, dashboard_title: str) -> bytes:
        """Simulates standard PDF Document rendering of the dashboard visual components."""
        pdf_content = (
            f"%PDF-1.4\n"
            f"%%Dashboard: {dashboard_title}\n"
            f"%%Metrics Summary: Total sales, margins, and active user distribution\n"
            f"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
            f"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
            f"3 0 obj << /Type /Page /MediaBox [0 0 595 842] >> endobj\n"
            f"%%EOF"
        )
        return pdf_content.encode()

    def export_html_report(self, dashboard_title: str, charts: List[Dict[str, Any]], theme_css: str) -> str:
        """Generates a complete standalone, interactive HTML report with charts and visual filters."""
        charts_json = json.dumps(charts)
        html_content = f"""<!DOCTYPE html>
<html>
<head>
    <title>{dashboard_title} - Standalone Interactive Report</title>
    <style>
        body {{ font-family: sans-serif; padding: 20px; background: #fafafa; }}
        {theme_css}
        .chart-card {{ background: white; border: 1px solid #ddd; padding: 15px; margin-bottom: 20px; border-radius: 6px; }}
        .interactive-btn {{ background: #3182ce; color: white; border: none; padding: 8px 12px; border-radius: 4px; cursor: pointer; }}
    </style>
</head>
<body>
    <h1>{dashboard_title}</h1>
    <p>This is a standalone interactive Afterday report. No server connection is required.</p>
    <div id="charts-container"></div>
    <script>
        const charts = {charts_json};
        const container = document.getElementById('charts-container');
        charts.forEach(c => {{
            const div = document.createElement('div');
            div.className = 'chart-card';
            div.innerHTML = `<h3>${{c.title}}</h3><p>Type: ${{c.type}}</p><button class="interactive-btn" onclick="alert('Filtering on ' + c.title)">Interactive Drill-down</button>`;
            container.appendChild(div);
        }});
    </script>
</body>
</html>"""
        return html_content

    def export_highres_png(self, dashboard_title: str) -> bytes:
        """Simulates rendering dashboard visualizations to a high-resolution PNG image."""
        png_magic = b"\x89PNG\r\n\x1a\n"
        png_metadata = f"IHDR: {dashboard_title} High-Res Thumbnail Representation".encode()
        return png_magic + png_metadata

    def generate_qr_code(self, report_url: str) -> str:
        """Generates a simulated vector QR code for fast mobile layout access."""
        return f"SIMULATED_QR_CODE_MATRIX_FOR_URL: {report_url}"

    def send_via_email(self, recipient: str, attachment_name: str, attachment_bytes: bytes) -> Dict[str, Any]:
        """Simulates emailing a secure report package directly."""
        return {
            "status": "sent",
            "to": recipient,
            "subject": f"Shared Afterday Report: {attachment_name}",
            "attachment": attachment_name,
            "size_bytes": len(attachment_bytes)
        }

    def share_on_lan(self, ip_address: str) -> Dict[str, Any]:
        """Simulates sharing dashboard securely over local area networks (LAN)."""
        return {
            "status": "broadcast_active",
            "lan_ip": ip_address,
            "port": 8200,
            "discoverable": True
        }
