import os
import json
import zipfile
import io
import hashlib
from typing import Dict, Any, Optional, Tuple

# Cryptography imports
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import serialization

VERSION = "1.0.0"

class AfterdayPackage:
    """
    Manages the creation, encryption, signing, reading, and extraction
    of `.afterday` proprietary portable report packages.
    """

    @staticmethod
    def derive_key(password: str, salt: bytes) -> bytes:
        """Derive an AES-256 key from a password using PBKDF2HMAC."""
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100_000,
        )
        return kdf.derive(password.encode())

    @classmethod
    def create_package(
        cls,
        dashboard_data: Dict[str, Any],
        datasets: Dict[str, str],  # mapping of table_name -> CSV content (or JSON string)
        password: Optional[str] = None,
        private_key_pem: Optional[bytes] = None,
        theme_info: Optional[Dict[str, Any]] = None,
        app_settings: Optional[Dict[str, Any]] = None,
    ) -> bytes:
        """
        Packs all dashboard components into an in-memory zip file.
        If a password is provided, the entire ZIP bytes are encrypted using AESGCM.
        If a private key is provided, a digital signature of the ZIP/encrypted data is generated.
        """
        zip_buffer = io.BytesIO()

        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            # Metadata with version tracking
            metadata = {
                "format_version": VERSION,
                "created_at": "2026-07-25T12:00:00Z",
                "features_required": ["relational_tables", "advanced_measures"],
                "thumbnail_path": "assets/thumbnail.png",
            }
            zf.writestr("metadata.json", json.dumps(metadata, indent=2))

            # Dashboard structure and visualizations
            zf.writestr("dashboard.json", json.dumps(dashboard_data, indent=2))

            # Datasets folder
            for table_name, content in datasets.items():
                zf.writestr(f"datasets/{table_name}.csv", content)

            # Theme info
            if theme_info:
                zf.writestr("theme.json", json.dumps(theme_info, indent=2))

            # Application settings
            if app_settings:
                zf.writestr("settings.json", json.dumps(app_settings, indent=2))

            # Mock binary assets (fonts/images/thumbnail)
            zf.writestr("assets/thumbnail.png", b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\rIDATx\x9cc`\x00\x00\x00\x02\x00\x01H\xaf\xa4q\x00\x00\x00\x00IEND\xaeB`\x82")
            zf.writestr("assets/custom_font.ttf", b"mockfontbytes")

        raw_zip_bytes = zip_buffer.getvalue()

        # Handle Encryption
        payload = raw_zip_bytes
        encrypted = False
        salt = b""
        if password:
            salt = os.urandom(16)
            key = cls.derive_key(password, salt)
            aesgcm = AESGCM(key)
            nonce = os.urandom(12)
            ciphertext = aesgcm.encrypt(nonce, raw_zip_bytes, None)
            # Standard package container: [salt (16 bytes)] [nonce (12 bytes)] [ciphertext]
            payload = salt + nonce + ciphertext
            encrypted = True

        # Digital Signature
        signature = b""
        if private_key_pem:
            private_key = serialization.load_pem_private_key(
                private_key_pem,
                password=None,
            )
            # Real RSA signature over payload
            signature = private_key.sign(
                payload,
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH,
                ),
                hashes.SHA256(),
            )

        # Build final package binary structure
        # [Magic Header: 8 bytes 'AFTERDAY']
        # [Flags: 1 byte: bit 0 = encrypted, bit 1 = signed]
        # [Sig Length: 4 bytes uint32]
        # [Signature data]
        # [Payload data]
        flags = 0
        if encrypted:
            flags |= 1
        if private_key_pem:
            flags |= 2

        sig_len = len(signature)
        header = b"AFTERDAY" + bytes([flags]) + sig_len.to_bytes(4, byteorder="big")

        return header + signature + payload

    @classmethod
    def read_package(
        cls,
        package_bytes: bytes,
        password: Optional[str] = None,
        public_key_pem: Optional[bytes] = None,
    ) -> Dict[str, Any]:
        """
        Unpacks and reads an `.afterday` portable report.
        Verifies signatures if public key is provided.
        Decrypts data if encrypted and password is provided.
        Returns a dictionary with metadata, dashboard, and datasets.
        """
        if not package_bytes.startswith(b"AFTERDAY"):
            raise ValueError("Invalid format: missing AFTERDAY header magic bytes.")

        flags = package_bytes[8]
        encrypted = bool(flags & 1)
        signed = bool(flags & 2)

        sig_len = int.from_bytes(package_bytes[9:13], byteorder="big")

        idx = 13
        signature = b""
        if signed:
            signature = package_bytes[idx : idx + sig_len]
            idx += sig_len

        payload = package_bytes[idx:]

        # Verify signature if requested/present
        if signed and public_key_pem:
            pub_key = serialization.load_pem_public_key(public_key_pem)
            try:
                pub_key.verify(
                    signature,
                    payload,
                    padding.PSS(
                        mgf=padding.MGF1(hashes.SHA256()),
                        salt_length=padding.PSS.MAX_LENGTH,
                    ),
                    hashes.SHA256(),
                )
                verified = True
            except Exception as e:
                raise ValueError(f"Digital signature verification failed! Code tampering suspected. Detail: {e}")
        elif signed:
            # We note it was signed but can't verify without public key
            verified = "unverified"
        else:
            verified = "unsigned"

        # Decrypt payload
        zip_bytes = payload
        if encrypted:
            if not password:
                raise ValueError("This package is password-protected and encrypted. Please provide a password.")

            # Parse structure: [salt (16 bytes)] [nonce (12 bytes)] [ciphertext]
            salt = payload[:16]
            nonce = payload[16:28]
            ciphertext = payload[28:]

            key = cls.derive_key(password, salt)
            aesgcm = AESGCM(key)
            try:
                zip_bytes = aesgcm.decrypt(nonce, ciphertext, None)
            except Exception:
                raise ValueError("Decryption failed: incorrect password or corrupted ciphertext.")

        # Extract contents of the ZIP
        results = {
            "metadata": {},
            "dashboard": {},
            "datasets": {},
            "theme": {},
            "settings": {},
            "signature_status": verified,
        }

        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            namelist = zf.namelist()

            if "metadata.json" in namelist:
                results["metadata"] = json.loads(zf.read("metadata.json").decode())

                # Forward/backward version compatibility warning
                pkg_ver = results["metadata"].get("format_version", "0.0.0")
                if pkg_ver > VERSION:
                    results["version_warning"] = f"Warning: This package is of version {pkg_ver}, which is newer than your app version {VERSION}. Some features might not render."

            if "dashboard.json" in namelist:
                results["dashboard"] = json.loads(zf.read("dashboard.json").decode())

            if "theme.json" in namelist:
                results["theme"] = json.loads(zf.read("theme.json").decode())

            if "settings.json" in namelist:
                results["settings"] = json.loads(zf.read("settings.json").decode())

            # Read CSV files in datasets folder
            for name in namelist:
                if name.startswith("datasets/") and name.endswith(".csv"):
                    table_name = name.split("/")[-1].replace(".csv", "")
                    results["datasets"][table_name] = zf.read(name).decode()

        return results


def generate_rsa_keypair() -> Tuple[bytes, bytes]:
    """Helper utility to generate standard PEM encoded RSA keys."""
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return private_pem, public_pem
