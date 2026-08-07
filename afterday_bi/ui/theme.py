DARK_THEME_CSS = """
/* Afterday BI Premium Dark Theme (Modern Fluent Style) */

QMainWindow {
    background-color: #1e1e1e;
    color: #f3f2f1;
}

QWidget {
    background-color: #1e1e1e;
    color: #f3f2f1;
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    font-size: 13px;
}

QMenuBar {
    background-color: #252526;
    border-bottom: 1px solid #3c3c3c;
}

QMenuBar::item {
    background-color: transparent;
    padding: 6px 12px;
}

QMenuBar::item:selected {
    background-color: #37373d;
}

QMenu {
    background-color: #252526;
    border: 1px solid #454545;
}

QMenu::item {
    padding: 6px 24px;
}

QMenu::item:selected {
    background-color: #0078d4;
    color: #ffffff;
}

/* Ribbon Bar Styles */
QTabWidget::pane {
    border: 1px solid #3c3c3c;
    background-color: #252526;
    top: -1px;
}

QTabBar::tab {
    background-color: #1e1e1e;
    border: 1px solid #3c3c3c;
    border-bottom-color: none;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
    padding: 8px 16px;
    margin-right: 2px;
    color: #cccccc;
}

QTabBar::tab:selected {
    background-color: #252526;
    border-bottom-color: #252526;
    color: #0078d4;
    font-weight: bold;
}

QTabBar::tab:hover {
    background-color: #2d2d30;
    color: #ffffff;
}

/* Tool Buttons / Ribbon Action buttons */
QToolButton, QPushButton {
    background-color: #2d2d30;
    border: 1px solid #3e3e42;
    border-radius: 4px;
    padding: 6px 12px;
    color: #f3f2f1;
}

QToolButton:hover, QPushButton:hover {
    background-color: #3e3e42;
    border-color: #0078d4;
}

QToolButton:pressed, QPushButton:pressed {
    background-color: #0078d4;
    border-color: #005a9e;
}

/* Input Fields & Text Editors */
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox {
    background-color: #2d2d30;
    border: 1px solid #3e3e42;
    border-radius: 4px;
    padding: 4px 8px;
    color: #f3f2f1;
}

QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus {
    border: 1px solid #0078d4;
}

/* List / Tree / Table Views */
QTreeView, QListView, QTableView {
    background-color: #252526;
    border: 1px solid #3c3c3c;
    gridline-color: #3c3c3c;
    color: #f3f2f1;
}

QHeaderView::section {
    background-color: #2d2d30;
    padding: 4px;
    border: 1px solid #3c3c3c;
    color: #cccccc;
}

QDockWidget {
    titlebar-close-icon: none;
    titlebar-normal-icon: none;
    background-color: #252526;
}

QDockWidget::title {
    background-color: #2d2d30;
    padding: 6px;
    font-weight: bold;
    border-bottom: 1px solid #3c3c3c;
}

QStatusBar {
    background-color: #0078d4;
    color: #ffffff;
}

QScrollBar:vertical {
    border: none;
    background-color: #1e1e1e;
    width: 12px;
    margin: 0px;
}

QScrollBar::handle:vertical {
    background-color: #424242;
    min-height: 20px;
    border-radius: 6px;
}

QScrollBar::handle:vertical:hover {
    background-color: #4f4f4f;
}
"""

LIGHT_THEME_CSS = """
/* Afterday BI Premium Light Theme (Modern Fluent Style) */

QMainWindow {
    background-color: #f3f2f1;
    color: #201f1e;
}

QWidget {
    background-color: #f3f2f1;
    color: #201f1e;
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    font-size: 13px;
}

QMenuBar {
    background-color: #ffffff;
    border-bottom: 1px solid #e1dfdd;
}

QMenuBar::item {
    background-color: transparent;
    padding: 6px 12px;
}

QMenuBar::item:selected {
    background-color: #f3f2f1;
}

QMenu {
    background-color: #ffffff;
    border: 1px solid #e1dfdd;
}

QMenu::item {
    padding: 6px 24px;
}

QMenu::item:selected {
    background-color: #0078d4;
    color: #ffffff;
}

/* Ribbon Bar Styles */
QTabWidget::pane {
    border: 1px solid #e1dfdd;
    background-color: #ffffff;
    top: -1px;
}

QTabBar::tab {
    background-color: #f3f2f1;
    border: 1px solid #e1dfdd;
    border-bottom-color: none;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
    padding: 8px 16px;
    margin-right: 2px;
    color: #605e5c;
}

QTabBar::tab:selected {
    background-color: #ffffff;
    border-bottom-color: #ffffff;
    color: #0078d4;
    font-weight: bold;
}

QTabBar::tab:hover {
    background-color: #edebe9;
    color: #201f1e;
}

/* Tool Buttons / Ribbon Action buttons */
QToolButton, QPushButton {
    background-color: #ffffff;
    border: 1px solid #d2d0ce;
    border-radius: 4px;
    padding: 6px 12px;
    color: #201f1e;
}

QToolButton:hover, QPushButton:hover {
    background-color: #f3f2f1;
    border-color: #0078d4;
}

QToolButton:pressed, QPushButton:pressed {
    background-color: #0078d4;
    border-color: #005a9e;
    color: #ffffff;
}

/* Input Fields & Text Editors */
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox {
    background-color: #ffffff;
    border: 1px solid #d2d0ce;
    border-radius: 4px;
    padding: 4px 8px;
    color: #201f1e;
}

QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus {
    border: 1px solid #0078d4;
}

/* List / Tree / Table Views */
QTreeView, QListView, QTableView {
    background-color: #ffffff;
    border: 1px solid #e1dfdd;
    gridline-color: #e1dfdd;
    color: #201f1e;
}

QHeaderView::section {
    background-color: #f3f2f1;
    padding: 4px;
    border: 1px solid #e1dfdd;
    color: #605e5c;
}

QDockWidget {
    background-color: #ffffff;
}

QDockWidget::title {
    background-color: #f3f2f1;
    padding: 6px;
    font-weight: bold;
    border-bottom: 1px solid #e1dfdd;
}

QStatusBar {
    background-color: #0078d4;
    color: #ffffff;
}
"""
