import os
import pytest
from PySide6.QtWidgets import QApplication
from afterday_bi.viewer import AfterdayViewerWindow

# Run headlessly in CI/sandboxes
os.environ["QT_QPA_PLATFORM"] = "offscreen"

@pytest.fixture(scope="session")
def q_app():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app

def test_viewer_init(q_app):
    viewer = AfterdayViewerWindow()
    assert viewer.is_viewer_mode == True
    assert "Viewer" in viewer.windowTitle()
    # Confirm ribbon editing features are disabled
    assert viewer.ribbon_tab.isEnabled() == False
