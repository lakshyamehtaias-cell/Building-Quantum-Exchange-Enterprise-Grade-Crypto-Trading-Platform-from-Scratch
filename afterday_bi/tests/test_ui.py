import sys
import os
import pytest
import pandas as pd
from PySide6.QtWidgets import QApplication, QDialog
from afterday_bi.ui.main_window import AfterdayMainWindow
from afterday_bi.ui.query_editor import QueryEditorDialog
from afterday_bi.ui.sql_editor import SqlEditorDialog

# Setup offscreen backend to run headlessly in CI/sandboxes
os.environ["QT_QPA_PLATFORM"] = "offscreen"

@pytest.fixture(scope="session")
def q_app():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app

def test_main_window_init(q_app):
    win = AfterdayMainWindow()
    assert win.windowTitle() == "Afterday BI Desktop Enterprise"
    assert len(win.doc_state.package.datasets) == 1
    assert "SalesData" in win.doc_state.package.datasets

    # Test Adding visual updates state
    win.add_new_visual("Bar")
    pages = win.doc_state.package.dashboard["pages"]
    assert len(pages[0]["visuals"]) == 1
    assert pages[0]["visuals"][0]["type"] == "bar"

def test_query_editor_dialog(q_app):
    df_sales = pd.DataFrame({
        "Region": ["North", "South"],
        "Sales": [12000.0, 9500.0]
    })
    data = {"SalesData": df_sales}

    dlg = QueryEditorDialog(data)
    assert dlg.selected_query == "SalesData"
    assert len(dlg.applied_steps["SalesData"]) == 1

    # Simulate transformation
    dlg.col_combo.setCurrentText("Region")
    dlg.op_combo.setCurrentText("Rename")
    dlg.val_input.setText("Location")
    dlg.apply_transformation()

    assert "Location" in dlg.data_frames["SalesData"].columns
    assert len(dlg.applied_steps["SalesData"]) == 2

def test_sql_editor_dialog(q_app):
    df_sales = pd.DataFrame({
        "Region": ["North", "South"],
        "Sales": [12000.0, 9500.0]
    })
    data = {"SalesData": df_sales}

    dlg = SqlEditorDialog(data)
    dlg.sql_input.setPlainText("SELECT * FROM SalesData WHERE Sales > 10000")
    dlg.run_sql_query()

    assert dlg.results_table.rowCount() == 1
    assert dlg.results_table.item(0, 0).text() == "North"
