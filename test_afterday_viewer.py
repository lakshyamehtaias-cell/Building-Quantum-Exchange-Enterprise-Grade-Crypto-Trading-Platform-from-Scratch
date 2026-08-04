import unittest
import sys
import os
import json
import zipfile
import io

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication
from afterday_viewer import AfterdayViewerApp, AfterdayCrypto, AfterdaySigner

# Global QApplication single instance for test suite runner execution
qt_app = QApplication.instance()
if not qt_app:
    qt_app = QApplication(sys.argv)

class TestAfterdayViewer(unittest.TestCase):
    def setUp(self):
        # Override QMessageBox static methods to avoid modal blocking in headless tests
        from PySide6.QtWidgets import QMessageBox
        self.original_msg_info = QMessageBox.information
        self.original_msg_warn = QMessageBox.warning
        self.original_msg_crit = QMessageBox.critical
        self.original_msg_quest = QMessageBox.question

        QMessageBox.information = lambda *args, **kwargs: QMessageBox.Ok
        QMessageBox.warning = lambda *args, **kwargs: QMessageBox.Ok
        QMessageBox.critical = lambda *args, **kwargs: QMessageBox.Ok
        QMessageBox.question = lambda *args, **kwargs: QMessageBox.Ok

        self.app = AfterdayViewerApp()

    def tearDown(self):
        from PySide6.QtWidgets import QMessageBox
        QMessageBox.information = self.original_msg_info
        QMessageBox.warning = self.original_msg_warn
        QMessageBox.critical = self.original_msg_crit
        QMessageBox.question = self.original_msg_quest
        self.app.close()

    def test_cryptography_aes_gcm_pbkdf2(self):
        """Test encryption and decryption round-trip."""
        secret = "litigation-secrecy-key-1024"
        payload = b"Top secret litigation case data rows payload."

        # Encrypt
        encrypted = AfterdayCrypto.encrypt_package(payload, secret)
        self.assertNotEqual(payload, encrypted)
        self.assertTrue(len(encrypted) > 44)

        # Decrypt
        decrypted = AfterdayCrypto.decrypt_package(encrypted, secret)
        self.assertEqual(payload, decrypted)

    def test_signatures_integrity_verification(self):
        """Test digital signatures creation and verification."""
        payload = b"CaseData_Prod_Payload"
        sig_hash = AfterdaySigner.generate_sha256_hash(payload)

        # Valid signature verify
        valid = AfterdaySigner.verify_signature(payload, sig_hash)
        self.assertTrue(valid)

        # Mismatched signature verify
        invalid = AfterdaySigner.verify_signature(payload + b"tampered", sig_hash)
        self.assertFalse(invalid)

    def test_viewer_empty_startup_and_page_switching(self):
        """Test companion viewer page list switching."""
        self.assertEqual(len(self.app.loaded_data), 0)
        self.app.layout_data = {
            "pages": [
                {"name": "Overview", "visualizations": []},
                {"name": "Audit", "visualizations": []}
            ]
        }
        self.app.page_list.clear()
        for p in self.app.layout_data["pages"]:
            self.app.page_list.addItem(p["name"])

        # Select first page
        self.app._on_page_row_changed(0)
        self.assertEqual(self.app.active_page_idx, 0)

        # Select second page
        self.app._on_page_row_changed(1)
        self.assertEqual(self.app.active_page_idx, 1)


if __name__ == "__main__":
    unittest.main()
