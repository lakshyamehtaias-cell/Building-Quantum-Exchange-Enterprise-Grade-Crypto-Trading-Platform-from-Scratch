import os
import pytest
import pandas as pd
from afterday_bi.core.file_package import AfterdayFilePackage
from afterday_bi.core.document import DocumentState
from afterday_bi.core.auth import SecurityManager
from afterday_bi.core.settings import SettingsManager
from afterday_bi.data.connection import ConnectionManager

def test_file_package_save_load(tmp_path):
    pkg = AfterdayFilePackage()
    pkg.metadata["author"] = "Jules Tester"
    pkg.datasets["SalesData"] = pd.DataFrame({
        "Region": ["North", "South"],
        "Sales": [1500, 2800]
    }).to_json(orient='records')

    filepath = os.path.join(tmp_path, "test.afterday")
    pkg.save(filepath)

    assert os.path.exists(filepath)

    loaded_pkg = AfterdayFilePackage()
    loaded_pkg.load(filepath)

    assert loaded_pkg.metadata["author"] == "Jules Tester"
    assert "SalesData" in loaded_pkg.datasets
    assert "North" in loaded_pkg.datasets["SalesData"]

def test_document_undo_redo():
    doc = DocumentState()
    assert len(doc.package.dashboard["pages"][0]["visuals"]) == 0

    vis = {"id": "v1", "type": "bar", "x": 100, "y": 100}
    doc.add_visual(0, vis)
    assert len(doc.package.dashboard["pages"][0]["visuals"]) == 1

    # Undo
    doc.history.undo()
    assert len(doc.package.dashboard["pages"][0]["visuals"]) == 0

    # Redo
    doc.history.redo()
    assert len(doc.package.dashboard["pages"][0]["visuals"]) == 1

def test_security_and_roles():
    sec = SecurityManager()
    assert sec.authenticate_user("admin", "secretpwd")
    assert sec.check_permission("default_user", "publish")
    sec.log_activity("default_user", "publish", "Main Dashboard")
    assert len(sec.audit_log) == 1
    assert sec.audit_log[0]["action"] == "publish"

def test_connection_manager():
    conn = ConnectionManager()
    df = conn.fetch_mock_enterprise_db("Snowflake")
    assert len(df) == 100
    assert "Sales" in df.columns
