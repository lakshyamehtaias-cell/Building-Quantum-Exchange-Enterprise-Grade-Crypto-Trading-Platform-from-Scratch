import os
import json
import hashlib
from typing import Dict, List, Any, Optional
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

class SecurityManager:
    """
    Manages user authentication, Role-Based Access Control (RBAC),
    AES encryption/decryption of secure files, and signature status.
    """

    # Defining operations and which roles have access to them
    ROLE_PERMISSIONS = {
        "Admin": ["create_report", "edit_report", "delete_report", "view_report", "export_report", "configure_settings"],
        "Designer": ["create_report", "edit_report", "view_report", "export_report"],
        "Viewer": ["view_report", "export_report"],
    }

    def __init__(self, storage_key: Optional[bytes] = None):
        # Generate or use a standard 256-bit symmetric key for secure local storage
        self.storage_key = storage_key or os.urandom(32)
        # Mock database of users, passwords (hashed), and roles
        self.users = {
            "admin": {"password_hash": self._hash_password("admin123"), "role": "Admin"},
            "designer": {"password_hash": self._hash_password("design123"), "role": "Designer"},
            "viewer": {"password_hash": self._hash_password("view123"), "role": "Viewer"},
        }
        self.sessions = {} # token -> username

    def _hash_password(self, password: str) -> str:
        """Hash a password securely using SHA-256."""
        return hashlib.sha256(password.encode()).hexdigest()

    def authenticate(self, username: str, password: str) -> Optional[str]:
        """Authenticate user and return a mock session token."""
        user = self.users.get(username)
        if user and user["password_hash"] == self._hash_password(password):
            token = f"token_{username}_{os.urandom(8).hex()}"
            self.sessions[token] = username
            return token
        return None

    def get_user_role(self, token: str) -> Optional[str]:
        """Retrieve user role based on session token."""
        username = self.sessions.get(token)
        if username:
            return self.users[username]["role"]
        return None

    def check_permission(self, token: str, operation: str) -> bool:
        """Check if a session token has permission to execute an operation."""
        role = self.get_user_role(token)
        if not role:
            return False
        allowed_ops = self.ROLE_PERMISSIONS.get(role, [])
        return operation in allowed_ops

    def encrypt_local_data(self, data: Dict[str, Any]) -> bytes:
        """Symmetrically encrypt metadata or local project data using AES-GCM."""
        plain_bytes = json.dumps(data).encode()
        aesgcm = AESGCM(self.storage_key)
        nonce = os.urandom(12)
        ciphertext = aesgcm.encrypt(nonce, plain_bytes, None)
        return nonce + ciphertext

    def decrypt_local_data(self, encrypted_bytes: bytes) -> Dict[str, Any]:
        """Decrypt symmetrically encrypted metadata or local project data."""
        nonce = encrypted_bytes[:12]
        ciphertext = encrypted_bytes[12:]
        aesgcm = AESGCM(self.storage_key)
        decrypted_bytes = aesgcm.decrypt(nonce, ciphertext, None)
        return json.loads(decrypted_bytes.decode())
