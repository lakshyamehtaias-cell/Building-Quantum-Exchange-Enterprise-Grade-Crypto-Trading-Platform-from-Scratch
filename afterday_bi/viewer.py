import sys
from PySide6.QtWidgets import QApplication
from afterday_bi.ui.main_window import AfterdayMainWindow

class AfterdayViewerWindow(AfterdayMainWindow):
    """
    Subclass of the main workspace configured strictly as a lightweight, read-only viewer.
    Implements:
    - Interactive Filtering
    - Bookmarks
    - Presentation/Fullscreen mode toggling
    - Read-only constraint (disabled Ribbon editor and query editor triggers)
    """
    def __init__(self):
        super().__init__(start_mode_viewer=True)
        # Add visual indicators and remove editing menus
        self.setWindowTitle("Afterday Viewer - Premium Companion Client (Read-Only)")
        self.status.showMessage("Viewer Mode: Double click to preview fields. All Ribbon tabs locked.")

def main():
    app = QApplication(sys.argv)
    window = AfterdayViewerWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == '__main__':
    main()
