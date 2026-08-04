import os
import tempfile
from flask import Flask, render_template, request, jsonify, send_file, make_response
from afterday_analytics.core.format import AfterdayPackage, generate_rsa_keypair
from afterday_analytics.core.engine import AnalyticalModel, Table, Relationship, CalculatedMeasure
from afterday_analytics.core.viewer import InteractiveViewer
from afterday_analytics.core.mobile import MobileExperience
from afterday_analytics.core.themes import ThemeManager, THEMES
from afterday_analytics.core.shortcuts import KeyboardShortcutManager
from afterday_analytics.core.autosave import AutosaveManager
from afterday_analytics.core.settings import SettingsModule
from afterday_analytics.core.sharing import MultiFormatExporter
from afterday_analytics.core.sdk import AfterdaySDK

app = Flask(__name__, template_folder="templates")

# Initialize global managers
settings_mgr = SettingsModule()
theme_mgr = ThemeManager()
shortcut_mgr = KeyboardShortcutManager()
autosave_mgr = AutosaveManager(backup_dir="afterday_backups")
sdk_mgr = AfterdaySDK()

# Mock keypair for digital signatures
private_pem, public_pem = generate_rsa_keypair()

# Initialize Analytical Model with Sample Data
model = AnalyticalModel()

# 1. Customers Table
customers_csv = """CustomerID,CustomerName,Country,Segment
C1,Alice,USA,Enterprise
C2,Bob,USA,Consumer
C3,Charlie,UK,Enterprise
C4,Diana,Germany,Consumer
C5,Evan,UK,Consumer
"""
model.add_table(Table.from_csv("Customers", customers_csv))

# 2. Orders Table
orders_csv = """OrderID,CustomerID,Category,Revenue,Quantity,Cost
O1,C1,Tech,1200.0,2,800.0
O2,C1,Furniture,500.0,1,400.0
O3,C2,Tech,800.0,1,500.0
O4,C3,Office,150.0,5,100.0
O5,C4,Tech,2000.0,4,1200.0
O6,C5,Furniture,1100.0,3,900.0
"""
model.add_table(Table.from_csv("Orders", orders_csv))

# Establish Relationship
model.add_relationship(Relationship("Customers", "CustomerID", "Orders", "CustomerID"))

# Add Calculated Measures
model.add_measure(CalculatedMeasure("TotalRevenue", "Orders", "Revenue", "SUM"))
model.add_measure(CalculatedMeasure("TotalCost", "Orders", "Cost", "SUM"))
model.add_measure(CalculatedMeasure("OrderCount", "Orders", "OrderID", "COUNT"))
model.add_measure(CalculatedMeasure("MaxRevenue", "Orders", "Revenue", "MAX"))

# Default visual configuration of dashboard
DEFAULT_DASHBOARD_DATA = {
    "title": "Afterday Executive Dashboard",
    "pages": ["Overview", "Detailed Sales"],
    "visualizations": [
        {"id": "viz1", "title": "Revenue by Category", "type": "BarChart", "table": "Orders", "measure": "TotalRevenue", "x": 0, "y": 0, "w": 6, "h": 4},
        {"id": "viz2", "title": "Order Volumes", "type": "LineChart", "table": "Orders", "measure": "OrderCount", "x": 6, "y": 0, "w": 6, "h": 4},
        {"id": "viz3", "title": "Customer Profitability", "type": "KpiCard", "table": "Orders", "measure": "TotalRevenue", "x": 0, "y": 4, "w": 12, "h": 4}
    ]
}

# Viewer model instance
viewer = InteractiveViewer(DEFAULT_DASHBOARD_DATA)
mobile_exp = MobileExperience()
exporter = MultiFormatExporter(model)

# Register a sample custom plugin
def custom_pie_render(data_list):
    return {"custom_render": "PieChart", "slices": len(data_list)}
sdk_mgr.register_chart("CustomPie", custom_pie_render, {"colors": "list"})


@app.route("/")
def index_page():
    """Renders the Afterday Dashboard Viewer HTML application."""
    # List of available themes for the dropdown
    available_themes = list(THEMES.keys())
    return render_template(
        "dashboard.html",
        title=DEFAULT_DASHBOARD_DATA["title"],
        pages=DEFAULT_DASHBOARD_DATA["pages"],
        visualizations=DEFAULT_DASHBOARD_DATA["visualizations"],
        themes=available_themes,
        shortcuts=shortcut_mgr.list_shortcuts(),
        current_theme="Corporate"
    )

@app.route("/api/query", methods=["POST"])
def run_query():
    """Queries the analytical model using active filters and visual measures."""
    req = request.json or {}
    target_table = req.get("table", "Orders")
    filters = req.get("filters", {})
    measures = req.get("measures", ["TotalRevenue", "OrderCount"])

    # Query model
    results = model.query(target_table, filters, measures)
    return jsonify(results)

@app.route("/api/theme/<name>", methods=["GET"])
def get_theme_api(name):
    """Retrieves a theme style definitions."""
    return jsonify(theme_mgr.get_theme(name))

@app.route("/api/settings", methods=["GET", "POST"])
def manage_settings():
    """Retrieves or updates global settings module preferences."""
    if request.method == "POST":
        settings_mgr.load_from_json(request.data.decode())
        return jsonify({"status": "success", "settings": settings_mgr.settings})
    return jsonify(settings_mgr.settings)

@app.route("/api/autosave", methods=["POST"])
def trigger_autosave():
    """Saves a snapshot state of filters and viewer."""
    req = request.json or {}
    state = {
        "filters": req.get("filters", {}),
        "theme": req.get("theme", "Corporate"),
        "page": req.get("page", "Overview")
    }
    msg = autosave_mgr.trigger_save(state)
    return jsonify({"status": "saved", "message": msg, "index": autosave_mgr.current_index})

@app.route("/api/autosave/undo", methods=["POST"])
def trigger_undo():
    """Restores the previous state in history."""
    state = autosave_mgr.undo()
    return jsonify({"restored": bool(state), "state": state})

@app.route("/api/autosave/redo", methods=["POST"])
def trigger_redo():
    """Re-applies the next state in history."""
    state = autosave_mgr.redo()
    return jsonify({"restored": bool(state), "state": state})

@app.route("/api/pack", methods=["POST"])
def pack_afterday_package():
    """
    Packs current dashboard metadata, visual properties, datasets,
    theme styles, and settings into a secure, encrypted, digitally-signed `.afterday` file.
    """
    req = request.json or {}
    password = req.get("password")

    # Build package components
    datasets = {
        "Customers": customers_csv,
        "Orders": orders_csv
    }

    pkg_bytes = AfterdayPackage.create_package(
        dashboard_data=DEFAULT_DASHBOARD_DATA,
        datasets=datasets,
        password=password,
        private_key_pem=private_pem,
        theme_info=theme_mgr.get_theme(req.get("theme", "Corporate")),
        app_settings=settings_mgr.settings
    )

    # Save package to temp file for download or send directly
    temp_dir = tempfile.gettempdir()
    filepath = os.path.join(temp_dir, "report.afterday")
    with open(filepath, "wb") as f:
        f.write(pkg_bytes)

    return jsonify({
        "status": "success",
        "filepath": filepath,
        "size_bytes": len(pkg_bytes),
        "signed": True,
        "encrypted": bool(password)
    })

@app.route("/api/unpack", methods=["POST"])
def unpack_afterday_package():
    """
    Unpacks and verifies an uploaded `.afterday` package file.
    Validates digital signature and decrypts using password if encrypted.
    """
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    password = request.form.get("password")

    file_bytes = file.read()
    try:
        results = AfterdayPackage.read_package(
            file_bytes,
            password=password,
            public_key_pem=public_pem
        )
        return jsonify({
            "status": "success",
            "metadata": results["metadata"],
            "dashboard": results["dashboard"],
            "theme": results["theme"],
            "settings": results["settings"],
            "datasets_count": len(results["datasets"]),
            "signature_status": results["signature_status"]
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/api/export/<format_type>", methods=["GET"])
def export_format_api(format_type):
    """
    Exports dashboard reporting data directly to various formats:
    PDF, HTML, PNG, Excel, CSV, JSON, Parquet.
    """
    dashboard_title = DEFAULT_DASHBOARD_DATA["title"]

    if format_type == "csv":
        csv_str = exporter.export_csv("Orders")
        response = make_response(csv_str)
        response.headers["Content-Disposition"] = "attachment; filename=orders.csv"
        response.headers["Content-Type"] = "text/csv"
        return response
    elif format_type == "json":
        json_str = exporter.export_json("Orders")
        response = make_response(json_str)
        response.headers["Content-Disposition"] = "attachment; filename=orders.json"
        response.headers["Content-Type"] = "application/json"
        return response
    elif format_type == "excel":
        xlsx_bytes = exporter.export_excel("Orders")
        response = make_response(xlsx_bytes)
        response.headers["Content-Disposition"] = "attachment; filename=orders.xls"
        response.headers["Content-Type"] = "application/vnd.ms-excel"
        return response
    elif format_type == "parquet":
        pq_bytes = exporter.export_parquet("Orders")
        response = make_response(pq_bytes)
        response.headers["Content-Disposition"] = "attachment; filename=orders.parquet"
        response.headers["Content-Type"] = "application/octet-stream"
        return response
    elif format_type == "pdf":
        pdf_bytes = exporter.export_pdf_report(dashboard_title)
        response = make_response(pdf_bytes)
        response.headers["Content-Disposition"] = "attachment; filename=report.pdf"
        response.headers["Content-Type"] = "application/pdf"
        return response
    elif format_type == "png":
        png_bytes = exporter.export_highres_png(dashboard_title)
        response = make_response(png_bytes)
        response.headers["Content-Disposition"] = "attachment; filename=dashboard.png"
        response.headers["Content-Type"] = "image/png"
        return response
    elif format_type == "html":
        theme_css = ".card { border-radius: 8px; }"
        html_str = exporter.export_html_report(dashboard_title, DEFAULT_DASHBOARD_DATA["visualizations"], theme_css)
        response = make_response(html_str)
        response.headers["Content-Disposition"] = "attachment; filename=dashboard_standalone.html"
        response.headers["Content-Type"] = "text/html"
        return response
    else:
        return jsonify({"error": f"Unsupported export format: {format_type}"}), 400

if __name__ == "__main__":
    app.run(port=5200, debug=True)
