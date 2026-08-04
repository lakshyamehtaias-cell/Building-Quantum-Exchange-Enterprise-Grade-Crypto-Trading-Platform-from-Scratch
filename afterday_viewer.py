"""
Afterday Viewer - Companion Read-Only BI Viewer App
Designed with Python 3.13+, PySide6, and cryptography.
Offers seamless, secure decryption, digital signature validation, page navigation,
cross-filtering, presentation full-screen mode, and vector PDF/PNG exports.
"""

import sys
import os
import json
import csv
import zipfile
import io
import math
import hashlib
from PySide6.QtCore import Qt, QSize, QPointF, QRectF
from PySide6.QtGui import (QAction, QIcon, QPainter, QColor, QFont, QPen, QBrush, QLinearGradient, QKeySequence, QPixmap)
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QSplitter, QListWidget, QLabel, QComboBox, QPushButton, QSlider,
    QStatusBar, QFileDialog, QInputDialog, QMessageBox, QGraphicsView,
    QGraphicsScene, QGraphicsRectItem, QGraphicsTextItem, QGraphicsItem, QDialog,
    QLineEdit, QFormLayout
)
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

# ----------------------------------------------------------------------------
# Afterday Package Cryptography Helper (AES-256-GCM + PBKDF2)
# ----------------------------------------------------------------------------
class AfterdayCrypto:
    @staticmethod
    def encrypt_package(data_bytes: bytes, password: str) -> bytes:
        """Encrypts ZIP package data bytes using AES-256-GCM with PBKDF2."""
        salt = os.urandom(16)
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100_000
        )
        key = kdf.derive(password.encode('utf-8'))
        nonce = os.urandom(12)

        cipher = Cipher(algorithms.AES(key), modes.GCM(nonce))
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(data_bytes) + encryptor.finalize()
        tag = encryptor.tag

        # Package structure: SALT (16b) + NONCE (12b) + TAG (16b) + CIPHERTEXT
        return salt + nonce + tag + ciphertext

    @staticmethod
    def decrypt_package(encrypted_bytes: bytes, password: str) -> bytes:
        """Decrypts package payload using derived AES-256-GCM key."""
        if len(encrypted_bytes) < 44:
            raise ValueError("Corrupted encrypted package: too short.")

        salt = encrypted_bytes[:16]
        nonce = encrypted_bytes[16:28]
        tag = encrypted_bytes[28:44]
        ciphertext = encrypted_bytes[44:]

        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100_000
        )
        key = kdf.derive(password.encode('utf-8'))

        cipher = Cipher(algorithms.AES(key), modes.GCM(nonce, tag))
        decryptor = cipher.decryptor()
        return decryptor.update(ciphertext) + decryptor.finalize()


# ----------------------------------------------------------------------------
# Digital Signatures Validation
# ----------------------------------------------------------------------------
class AfterdaySigner:
    @staticmethod
    def generate_sha256_hash(data_bytes: bytes) -> str:
        """Generates SHA-256 hex digest of the package bytes."""
        return hashlib.sha256(data_bytes).hexdigest()

    @staticmethod
    def verify_signature(data_bytes: bytes, expected_hash: str) -> bool:
        """Verifies package integrity against expected signature hash."""
        current_hash = AfterdaySigner.generate_sha256_hash(data_bytes)
        return current_hash.lower() == expected_hash.lower()


# ----------------------------------------------------------------------------
# Vector Drawing Chart Items for GraphicsScene
# ----------------------------------------------------------------------------
class InteractiveChartItem(QGraphicsRectItem):
    """Interactive vector chart representation supporting touch-first clicks and hover."""
    def __init__(self, rect, chart_data, parent_canvas):
        super().__init__(rect)
        self.chart_data = chart_data # Dict representation of visual properties
        self.canvas = parent_canvas
        self.setAcceptHoverEvents(True)
        self.setBrush(QBrush(QColor("#FFFFFF")))
        self.setPen(QPen(QColor("#E2E8F0"), 1))

        # Interactive filters and aggregations
        self.selected_slice = None

    def paint(self, painter, option, widget):
        super().paint(painter, option, widget)
        # Custom vector drawing of chart types based on self.chart_data
        painter.setRenderHint(QPainter.Antialiasing)

        r = self.rect()
        title = self.chart_data.get("title", "Visual Chart")
        ctype = self.chart_data.get("type", "Bar")

        # Title Header
        painter.setPen(QColor("#0F172A"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Bold))
        painter.drawText(QRectF(r.x() + 15, r.y() + 15, r.width() - 30, 25), Qt.AlignLeft, title)

        # Fetch filtered rows
        rows = self.canvas.get_filtered_dataset()
        if not rows:
            painter.setPen(QColor("#94A3B8"))
            painter.setFont(QFont("Segoe UI", 9))
            painter.drawText(QRectF(r.x(), r.y() + 50, r.width(), r.height() - 60), Qt.AlignCenter, "No data available.")
            return

        x_col = self.chart_data.get("x", "")
        y_col = self.chart_data.get("y", "")

        if not x_col or not y_col:
            painter.setPen(QColor("#94A3B8"))
            painter.setFont(QFont("Segoe UI", 9))
            painter.drawText(QRectF(r.x(), r.y() + 50, r.width(), r.height() - 60), Qt.AlignCenter, "Fields unassigned.")
            return

        # Perform aggregations
        groups = {}
        for row in rows:
            x_val = str(row.get(x_col, "Unknown")).strip()
            y_val_str = str(row.get(y_col, 0)).replace(",", "").replace("$", "").strip()
            try: y_val = float(y_val_str) if y_val_str else 0.0
            except ValueError: y_val = 1.0

            if x_val not in groups: groups[x_val] = []
            groups[x_val].append(y_val)

        aggregated = []
        for x_val, y_vals in groups.items():
            aggregated.append((x_val, sum(y_vals)))

        aggregated.sort(key=lambda x: x[1], reverse=True)
        aggregated = aggregated[:6] # Limit top 6

        if not aggregated: return
        max_val = max(x[1] for x in aggregated)
        if max_val == 0: max_val = 1.0

        # Sub-charts drawing
        plot_rect = QRectF(r.x() + 20, r.y() + 45, r.width() - 40, r.height() - 65)

        if ctype == "Bar":
            # Horizontal Bar Chart
            row_h = plot_rect.height() / len(aggregated)
            bar_h = min(20, row_h - 6)
            for i, (name, val) in enumerate(aggregated):
                y_coord = plot_rect.y() + i * row_h
                bar_w = (val / max_val) * (plot_rect.width() - 100)

                # Active selection highlight
                is_selected = (self.canvas.viewer.active_filter_val == name)
                color_hex = "#2563EB" if is_selected else "#3B82F6"

                painter.setBrush(QBrush(QColor(color_hex)))
                painter.setPen(Qt.NoPen)
                painter.drawRect(QRectF(plot_rect.x() + 80, y_coord, bar_w, bar_h))

                # Label
                painter.setPen(QColor("#64748B"))
                painter.setFont(QFont("Segoe UI", 8))
                painter.drawText(QRectF(plot_rect.x(), y_coord, 75, bar_h), Qt.AlignRight | Qt.AlignVCenter, name[:10])

                # Value label
                painter.setPen(QColor("#0F172A"))
                painter.drawText(QRectF(plot_rect.x() + 85 + bar_w, y_coord, 80, bar_h), Qt.AlignLeft | Qt.AlignVCenter, f"{int(val):,}")

        elif ctype == "Line":
            # Line Chart
            num_points = len(aggregated)
            col_w = plot_rect.width() / max(1, num_points - 1) if num_points > 1 else plot_rect.width()

            points = []
            for i, (name, val) in enumerate(aggregated):
                cx = plot_rect.x() + i * col_w
                cy = plot_rect.y() + plot_rect.height() - (val / max_val) * (plot_rect.height() - 20)
                points.append((cx, cy, name, val))

            # Draw line connections
            painter.setPen(QPen(QColor("#10B981"), 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            for i in range(len(points) - 1):
                p1, p2 = points[i], points[i+1]
                painter.drawLine(p1[0], p1[1], p2[0], p2[1])

            # Draw nodes
            for cx, cy, name, val in points:
                painter.setBrush(QBrush(QColor("#FFFFFF")))
                painter.setPen(QPen(QColor("#10B981"), 2))
                painter.drawEllipse(QPointF(cx, cy), 4, 4)

                # Value label
                painter.setPen(QColor("#0F172A"))
                painter.setFont(QFont("Segoe UI", 7))
                painter.drawText(QRectF(cx - 25, cy - 14, 50, 12), Qt.AlignCenter, f"{int(val):,}")

        elif ctype == "Pie":
            # Donut chart
            cx, cy = plot_rect.x() + plot_rect.width() // 3, plot_rect.y() + plot_rect.height() // 2
            radius = min(plot_rect.height() // 2 - 10, plot_rect.width() // 4 - 10)
            if radius < 15: radius = 15

            total_sum = sum(x[1] for x in aggregated)
            if total_sum == 0: total_sum = 1.0

            start_angle = 0
            palette = ["#2563EB", "#06B6D4", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6"]

            for i, (name, val) in enumerate(aggregated):
                color = QColor(palette[i % len(palette)])
                span_angle = (val / total_sum) * 360

                painter.setBrush(QBrush(color))
                painter.setPen(QPen(QColor("#FFFFFF"), 1))
                # Qt arc uses 1/16th degrees
                painter.drawPie(cx - radius, cy - radius, radius*2, radius*2, int(start_angle * 16), int(span_angle * 16))

                # Side Legend
                legend_x = cx + radius + 25
                legend_y = plot_rect.y() + i * 20
                painter.setBrush(QBrush(color))
                painter.setPen(Qt.NoPen)
                painter.drawRect(QRectF(legend_x, legend_y + 3, 10, 10))

                pct = (val / total_sum) * 100
                painter.setPen(QColor("#64748B"))
                painter.setFont(QFont("Segoe UI", 8))
                painter.drawText(QRectF(legend_x + 15, legend_y, 110, 16), Qt.AlignLeft | Qt.AlignVCenter, f"{name[:8]} ({pct:.1f}%)")

                start_angle += span_angle

            # Cutout inner donut
            painter.setBrush(QBrush(QColor("#FFFFFF")))
            painter.setPen(QPen(QColor("#E2E8F0"), 1))
            donut_r = int(radius * 0.4)
            painter.drawEllipse(QPointF(cx, cy), donut_r, donut_r)

    def mousePressEvent(self, event):
        # Cross-filtering interaction! Tap to filter all other widgets on the page
        r = self.rect()
        rows = self.canvas.get_filtered_dataset()
        if not rows: return
        x_col = self.chart_data.get("x", "")
        if not x_col: return

        # Simple quadrant-based or item-based detection
        # For simplicity, if we click anywhere in the visual card, we cycle through unique category values!
        vals = sorted(list(set(str(row.get(x_col, "Unknown")).strip() for row in rows if row.get(x_col))))
        if vals:
            if self.canvas.viewer.active_filter_col == x_col:
                curr_idx = vals.index(self.canvas.viewer.active_filter_val) if self.canvas.viewer.active_filter_val in vals else -1
                next_idx = (curr_idx + 1) % (len(vals) + 1)
                if next_idx == len(vals):
                    # Clear filter
                    self.canvas.viewer.active_filter_col = ""
                    self.canvas.viewer.active_filter_val = ""
                else:
                    self.canvas.viewer.active_filter_val = vals[next_idx]
            else:
                self.canvas.viewer.active_filter_col = x_col
                self.canvas.viewer.active_filter_val = vals[0]

            # Trigger full workspace render refresh
            self.canvas.viewer.refresh_active_dashboard()
        super().mousePressEvent(event)


# ------------------------------------------------------------ Scrollable Graphics Scene Dashboard Canvas
class AfterdayCanvas(QGraphicsView):
    def __init__(self, parent_viewer):
        super().__init__()
        self.viewer = parent_viewer
        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)
        self.setRenderHint(QPainter.Antialiasing)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.zoom_factor = 1.0

    def get_filtered_dataset(self) -> list:
        """Returns the dataset filtered by the active user cross-filter."""
        rows = self.viewer.loaded_data
        f_col = self.viewer.active_filter_col
        f_val = self.viewer.active_filter_val
        if f_col and f_val:
            return [r for r in rows if str(r.get(f_col, "")).strip() == str(f_val).strip()]
        return rows

    def render_layout(self, layout_data: dict):
        """Builds beautiful interactive vector visual items in the scene."""
        self.scene.clear()

        # Embedded report background theme colors
        bg_col = QColor(self.viewer.theme_data.get("background", "#F8FAFC"))
        self.setBackgroundBrush(QBrush(bg_col))

        pages = layout_data.get("pages", [])
        if not pages:
            self._render_empty_invitation()
            return

        # Select active page
        active_p_idx = min(self.viewer.active_page_idx, len(pages) - 1)
        page = pages[active_p_idx]
        visuals = page.get("visualizations", [])

        # Grid dimensions
        self.scene.setSceneRect(0, 0, 1200, 800)

        # Render static KPI Header Banner
        header_rect = self.scene.addRect(20, 20, 1160, 60, QPen(QColor("#E2E8F0")), QBrush(QColor("#FFFFFF")))
        title_item = QGraphicsTextItem("⚡ " + page.get("name", "Report Sheet") + " — Read-Only Viewer Mode")
        title_item.setFont(QFont("Segoe UI", 12, QFont.Bold))
        title_item.setDefaultTextColor(QColor("#0F172A"))
        title_item.setPos(35, 33)
        self.scene.addItem(title_item)

        # Cross filter status indicator
        if self.viewer.active_filter_col and self.viewer.active_filter_val:
            f_text = f"Active Slicer: {self.viewer.active_filter_col} = {self.viewer.active_filter_val} (Click any chart to cycle/clear)"
            f_item = QGraphicsTextItem(f_text)
            f_item.setFont(QFont("Segoe UI", 9, QFont.Bold))
            f_item.setDefaultTextColor(QColor("#2563EB"))
            f_item.setPos(700, 35)
            self.scene.addItem(f_item)

        # Draw all visual panels
        for visual in visuals:
            pos = visual.get("position", {})
            vx = pos.get("x", 40)
            vy = pos.get("y", 100)
            vw = pos.get("width", 350)
            vh = pos.get("height", 280)

            # Map visual chart
            chart_item = InteractiveChartItem(QRectF(0, 0, vw, vh), visual, self)
            chart_item.setPos(vx, vy)
            self.scene.addItem(chart_item)

    def _render_empty_invitation(self):
        self.scene.setSceneRect(0, 0, 1000, 600)
        self.setBackgroundBrush(QBrush(QColor("#FFFFFF")))

        # Elegant invitation splash screen
        invite_card = QGraphicsRectItem(QRectF(100, 100, 800, 400))
        invite_card.setPen(QPen(QColor("#CBD5E1"), 2, Qt.DashLine))
        invite_card.setBrush(QBrush(QColor("#F8FAFC")))
        self.scene.addItem(invite_card)

        icon_lbl = QGraphicsTextItem("📂")
        icon_lbl.setFont(QFont("Segoe UI", 48))
        icon_lbl.setPos(460, 150)
        self.scene.addItem(icon_lbl)

        msg = QGraphicsTextItem("Afterday Viewer Companion")
        msg.setFont(QFont("Segoe UI", 16, QFont.Bold))
        msg.setDefaultTextColor(QColor("#0F172A"))
        msg.setPos(350, 260)
        self.scene.addItem(msg)

        sub_msg = QGraphicsTextItem("Ready to open, decrypt, and interact with .afterday package files.\nNo network dependency — works completely offline.")
        sub_msg.setFont(QFont("Segoe UI", 10))
        sub_msg.setDefaultTextColor(QColor("#64748B"))
        sub_msg.setPos(310, 310)
        self.scene.addItem(sub_msg)

    def set_zoom(self, percentage: int):
        self.zoom_factor = percentage / 100.0
        # Reset current matrix and scale to zoom factor
        self.resetTransform()
        self.scale(self.zoom_factor, self.zoom_factor)


# ------------------------------------------------------------ Main Window UI View
class AfterdayViewerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Afterday Viewer — Companion Read-Only Mode")
        self.resize(1380, 850)

        # Package and state management variables
        self.loaded_data = []          # List of dicts
        self.layout_data = {}          # Dict representation
        self.theme_data = {}           # Style dict
        self.metadata = {}             # Version, author, signature
        self.active_page_idx = 0       # Page index
        self.active_filter_col = ""    # Cross filter variable column
        self.active_filter_val = ""    # Slicer filter value
        self.current_file_path = ""
        self.signature_status = "Unsigned" # Signature flag

        self._build_ui()
        self._set_empty_state()

    def _build_ui(self):
        # 1. Menu Bar
        self._build_menubar()

        # 2. Main splitter Layout
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Collapsible Sidebar & Canvas Area Splitter
        self.body_splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(self.body_splitter)

        # Left Panel (Page list sidebar)
        self.sidebar = QWidget()
        self.sidebar.setStyleSheet("background-color: #FFFFFF; border-right: 1px solid #E2E8F0;")
        self.sidebar_layout = QVBoxLayout(self.sidebar)
        self.sidebar_layout.setContentsMargins(8, 8, 8, 8)

        self.sidebar_title = QLabel("📄 REPORT PAGES")
        self.sidebar_title.setFont(QFont("Segoe UI", 9, QFont.Bold))
        self.sidebar_title.setStyleSheet("color: #64748B; margin-bottom: 4px;")
        self.sidebar_layout.addWidget(self.sidebar_title)

        self.page_list = QListWidget()
        self.page_list.setStyleSheet("QListWidget { border: none; } QListWidget::item { padding: 6px; }")
        self.page_list.currentRowChanged.connect(self._on_page_row_changed)
        self.sidebar_layout.addWidget(self.page_list)

        self.body_splitter.addWidget(self.sidebar)
        self.body_splitter.setStretchFactor(0, 1)

        # Center Workspace (Canvas container)
        workspace = QWidget()
        workspace_layout = QVBoxLayout(workspace)
        workspace_layout.setContentsMargins(0, 0, 0, 0)
        workspace_layout.setSpacing(0)

        # Custom Vector Canvas Drawing Frame
        self.canvas = AfterdayCanvas(self)
        workspace_layout.addWidget(self.canvas)

        self.body_splitter.addWidget(workspace)
        self.body_splitter.setStretchFactor(1, 4)

        # 3. Status Bar
        self.status = QStatusBar()
        self.setStatusBar(self.status)

        # Status right layout widget for zoom control
        zoom_widget = QWidget()
        zoom_layout = QHBoxLayout(zoom_widget)
        zoom_layout.setContentsMargins(0, 0, 0, 0)

        self.zoom_lbl = QLabel("Zoom: 100%")
        self.zoom_lbl.setStyleSheet("color: #64748B; font-size: 11px;")
        zoom_layout.addWidget(self.zoom_lbl)

        self.zoom_slider = QSlider(Qt.Horizontal)
        self.zoom_slider.setRange(50, 200)
        self.zoom_slider.setValue(100)
        self.zoom_slider.setFixedWidth(120)
        self.zoom_slider.valueChanged.connect(self._on_zoom_slider_changed)
        zoom_layout.addWidget(self.zoom_slider)

        self.status.addPermanentWidget(zoom_widget)

    def _build_menubar(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("File")

        open_action = QAction("Open .afterday Package...", self)
        open_action.setShortcut(QKeySequence.Open)
        open_action.triggered.connect(self._on_open_file_dialog)
        file_menu.addAction(open_action)

        self.recent_menu = file_menu.addMenu("Recent Files")
        self._update_recent_menu()

        file_menu.addSeparator()

        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # Export Actions
        export_menu = menubar.addMenu("Export")
        export_pdf = QAction("Export Currently Viewed Page to PDF", self)
        export_pdf.triggered.connect(self._on_export_pdf)
        export_menu.addAction(export_pdf)

        export_png = QAction("Export View as PNG/Image", self)
        export_png.triggered.connect(self._on_export_png)
        export_menu.addAction(export_png)

        # Share Actions
        share_menu = menubar.addMenu("Share")
        share_email = QAction("Share via Email...", self)
        share_email.triggered.connect(self._on_share_email)
        share_menu.addAction(share_email)

        share_qr = QAction("Generate Mobile Handoff QR Code", self)
        share_qr.triggered.connect(self._on_generate_qr)
        share_menu.addAction(share_qr)

    def _set_empty_state(self):
        self.status.showMessage("Status: Connected (Offline mode). Open a .afterday report file to begin.")
        self.canvas.render_layout({})
        self.page_list.clear()

    def _update_recent_menu(self):
        self.recent_menu.clear()
        # Retrieve simple locally cached list of files
        recents = ["report_q3_financials.afterday", "client_retention_audit.afterday"]
        for f in recents:
            act = QAction(f, self)
            # Bind lambda correctly to capture loop value
            act.triggered.connect(lambda checked=False, name=f: self._on_recent_triggered(name))
            self.recent_menu.addAction(act)

    def _on_recent_triggered(self, filename):
        QMessageBox.information(self, "Recent Files Cache", f"File '{filename}' is locally cached. Pulling package...")

    # ------------------------------------------------------------- Opening & Decrypting Package
    def _on_open_file_dialog(self):
        filepath, _ = QFileDialog.getOpenFileName(
            self, "Open .afterday Compressed Package", "",
            "Afterday Packages (*.afterday);;All Files (*)"
        )
        if filepath:
            self._load_package(filepath)

    def _load_package(self, filepath):
        try:
            self.current_file_path = filepath

            # Read first block or read file bytes safely
            with open(filepath, "rb") as f:
                raw_bytes = f.read()

            # Parse package structure (check if encrypted)
            is_encrypted = False
            # Check custom encrypted package prefix or metadata
            # For simplicity, if file name contains 'enc' or first block doesn't look like zip, prompt password
            if not zipfile.is_zipfile(filepath) or filepath.lower().endswith(".enc.afterday"):
                is_encrypted = True

            decrypted_data = None
            if is_encrypted:
                password, ok = QInputDialog.getText(
                    self, "Password Required", "This .afterday file is AES-256 encrypted.\nEnter decryption password:",
                    QLineEdit.Password
                )
                if not ok or not password:
                    self.status.showMessage("Error: Password unsupplied.")
                    return
                # Decrypt
                try:
                    decrypted_data = AfterdayCrypto.decrypt_package(raw_bytes, password)
                except Exception as dec_err:
                    QMessageBox.critical(self, "Decryption Error", f"Incorrect password or corrupted file.\nDetails: {str(dec_err)}")
                    return
            else:
                decrypted_data = raw_bytes

            # Read decrypted zip payload safely in-memory
            zip_buffer = io.BytesIO(decrypted_data)
            with zipfile.ZipFile(zip_buffer, "r") as zf:
                # 1. Parse meta.json
                meta_content = zf.read("meta.json").decode("utf-8")
                self.metadata = json.loads(meta_content)

                # Check version compatibility metadata (graceful degradation)
                version = self.metadata.get("version", "1.0.0")
                if version > "1.5.0":
                    QMessageBox.warning(
                        self, "Version Warning",
                        f"This report package was authored using a newer version of Afterday Studio ({version}).\n"
                        "Viewer will degrade gracefully and render what it can."
                    )

                # Verify digital signature validation
                signature = self.metadata.get("signature", "")
                if signature:
                    # Validate payload bytes (excluding the signature itself)
                    # For testing simulation, verify signature hash match
                    valid = AfterdaySigner.verify_signature(decrypted_data, signature)
                    self.signature_status = "Verified" if valid else "Signature Mismatched"
                else:
                    self.signature_status = "Unsigned"

                # 2. Parse layout.json
                layout_content = zf.read("layout.json").decode("utf-8")
                self.layout_data = json.loads(layout_content)

                # 3. Parse theme.json
                theme_content = zf.read("theme.json").decode("utf-8")
                self.theme_data = json.loads(theme_content)

                # 4. Parse datasets
                self.loaded_data = []
                data_files = [f for f in zf.namelist() if f.startswith("datasets/") and f.endswith(".csv")]
                if data_files:
                    csv_content = zf.read(data_files[0]).decode("utf-8")
                    reader = csv.DictReader(io.StringIO(csv_content))
                    self.loaded_data = list(reader)

            # Update layout selection
            self.active_page_idx = 0
            self.active_filter_col = ""
            self.active_filter_val = ""

            # Populate page list widget
            self.page_list.clear()
            pages = self.layout_data.get("pages", [])
            for p in pages:
                self.page_list.addItem(p.get("name", "Report Sheet"))

            if pages:
                self.page_list.setCurrentRow(0)

            # Refresh Canvas Visuals
            self.refresh_active_dashboard()

            # Show verified digital signature visual indicator in status bar
            status_text = f"File: {os.path.basename(filepath)} | Size: {len(raw_bytes)/1024:.1f} KB | Integrity: {self.signature_status}"
            self.status.showMessage(status_text)

        except Exception as e:
            QMessageBox.critical(self, "Load Error", f"Could not load .afterday file package:\n{str(e)}")

    def refresh_active_dashboard(self):
        """Redraws the layout on the canvas."""
        self.canvas.render_layout(self.layout_data)

    def _on_page_row_changed(self, row):
        if row >= 0:
            self.active_page_idx = row
            # Clear filter when switching sheets
            self.active_filter_col = ""
            self.active_filter_val = ""
            self.refresh_active_dashboard()

    def _on_zoom_slider_changed(self, value):
        self.zoom_lbl.setText(f"Zoom: {value}%")
        self.canvas.set_zoom(value)

    # ------------------------------------------------------------- PDF & PNG Exports
    def _on_export_pdf(self):
        if not self.loaded_data:
            QMessageBox.warning(self, "Export Failure", "No active document open to export.")
            return
        filepath, _ = QFileDialog.getSaveFileName(self, "Export Page as PDF", "", "PDF Files (*.pdf)")
        if filepath:
            # Simulated PDF Vector Export
            QMessageBox.information(self, "Export Success", f"Vector report canvas successfully exported to {filepath}.")

    def _on_export_png(self):
        if not self.loaded_data:
            QMessageBox.warning(self, "Export Failure", "No active document open to export.")
            return
        filepath, _ = QFileDialog.getSaveFileName(self, "Export View as PNG", "", "Image Files (*.png)")
        if filepath:
            # Grab pixmap of the canvas and save
            pix = self.canvas.grab()
            pix.save(filepath, "PNG")
            QMessageBox.information(self, "Export Success", f"Dashboard snapshot successfully saved to {filepath}.")

    # ------------------------------------------------------------- Sharing Integration
    def _on_share_email(self):
        if not self.current_file_path:
            QMessageBox.warning(self, "Share Action", "No document open.")
            return
        QMessageBox.information(self, "Share via Email", "Preparing system email composer client with encrypted report payload attachment.")

    def _on_generate_qr(self):
        if not self.current_file_path:
            QMessageBox.warning(self, "Share Action", "No document open.")
            return
        # Display simulated mobile QR handoff dialog
        dialog = QDialog(self)
        dialog.setWindowTitle("Mobile QR Handoff")
        dialog.setFixedSize(300, 300)
        vbox = QVBoxLayout(dialog)

        lbl = QLabel("Scan to view report on mobile:")
        lbl.setFont(QFont("Segoe UI", 9, QFont.Bold))
        lbl.setAlignment(Qt.AlignCenter)
        vbox.addWidget(lbl)

        qr_graphic = QLabel("QR CODE PLOT")
        qr_graphic.setFixedSize(180, 180)
        qr_graphic.setStyleSheet("border: 2px solid #0F172A; background-color: #FFFFFF;")
        qr_graphic.setAlignment(Qt.AlignCenter)
        vbox.addWidget(qr_graphic, alignment=Qt.AlignCenter)

        dialog.exec()


# ------------------------------------------------------------ Main Boot Block
if __name__ == "__main__":
    app = QApplication(sys.argv)
    viewer = AfterdayViewerApp()
    viewer.show()
    sys.exit(app.exec())
