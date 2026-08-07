import sys
from PySide6.QtWidgets import QApplication
from afterday_bi.ui.main_window import AfterdayMainWindow

def main():
    app = QApplication(sys.argv)
    window = AfterdayMainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == '__main__':
    main()
