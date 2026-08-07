import os
import json
import zipfile
import base64
import hmac
import hashlib
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend

# A fixed secret key and salt for file package encryption/decryption (commercial software pattern)
SECRET_KEY_SEED = b"afterday-bi-enterprise-secure-key"
SALT = b"afterday-bi-salt"

def derive_keys():
    # Simple derivation of AES key and HMAC key
    aes_key = hashlib.pbkdf2_hmac('sha256', SECRET_KEY_SEED, SALT, 100000, 32)
    hmac_key = hashlib.pbkdf2_hmac('sha256', SECRET_KEY_SEED, SALT, 100000, 32)
    return aes_key, hmac_key

def encrypt_data(data: bytes) -> bytes:
    aes_key, hmac_key = derive_keys()
    iv = os.urandom(16)
    cipher = Cipher(algorithms.AES(aes_key), modes.CFB(iv), backend=default_backend())
    encryptor = cipher.encryptor()
    encrypted_body = encryptor.update(data) + encryptor.finalize()

    # Calculate HMAC signature over standard IV + encrypted body
    h = hmac.new(hmac_key, iv + encrypted_body, hashlib.sha256)
    signature = h.digest()

    # Pack: IV (16) + Signature (32) + Encrypted Body
    return iv + signature + encrypted_body

def decrypt_data(packed_data: bytes) -> bytes:
    if len(packed_data) < 48:
        raise ValueError("Invalid afterday packaged data structure.")

    aes_key, hmac_key = derive_keys()
    iv = packed_data[:16]
    signature = packed_data[16:48]
    encrypted_body = packed_data[48:]

    # Verify HMAC
    h = hmac.new(hmac_key, iv + encrypted_body, hashlib.sha256)
    if not hmac.compare_digest(h.digest(), signature):
        raise ValueError("Digital signature verification failed! The file might be corrupted or tampered.")

    cipher = Cipher(algorithms.AES(aes_key), modes.CFB(iv), backend=default_backend())
    decryptor = cipher.decryptor()
    return decryptor.update(encrypted_body) + decryptor.finalize()

class AfterdayFilePackage:
    """
    Afterday BI Proprietary file model (.afterday).
    It manages compressing, encrypting, and signing dashboards, visual layouts,
    queries, measures, datasets, and custom user settings.
    """
    def __init__(self):
        self.metadata = {
            "version": "1.0.0",
            "author": "Afterday User",
            "app": "Afterday BI"
        }
        self.dashboard = {
            "pages": [
                {"name": "Page 1", "visuals": [], "filters": []}
            ]
        }
        self.relationships = []
        self.measures = []
        self.queries = {}  # query_name: { "source": ..., "steps": [...] }
        self.datasets = {}  # query_name: pandas dataframe as json string
        self.themes = {"mode": "dark"}
        self.bookmarks = []
        self.user_settings = {}

    def to_dict(self):
        return {
            "metadata": self.metadata,
            "dashboard": self.dashboard,
            "relationships": self.relationships,
            "measures": self.measures,
            "queries": self.queries,
            "datasets": self.datasets,
            "themes": self.themes,
            "bookmarks": self.bookmarks,
            "user_settings": self.user_settings
        }

    def from_dict(self, d: dict):
        self.metadata = d.get("metadata", self.metadata)
        self.dashboard = d.get("dashboard", self.dashboard)
        self.relationships = d.get("relationships", self.relationships)
        self.measures = d.get("measures", self.measures)
        self.queries = d.get("queries", self.queries)
        self.datasets = d.get("datasets", self.datasets)
        self.themes = d.get("themes", self.themes)
        self.bookmarks = d.get("bookmarks", self.bookmarks)
        self.user_settings = d.get("user_settings", self.user_settings)

    def save(self, filepath: str):
        # Create a temporary directory/ZIP memory structure
        import tempfile
        with tempfile.TemporaryDirectory() as tmpdir:
            zip_path = os.path.join(tmpdir, "package.zip")
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                # Write individual JSON metadata components
                zf.writestr("layout.json", json.dumps({
                    "metadata": self.metadata,
                    "dashboard": self.dashboard,
                    "relationships": self.relationships,
                    "measures": self.measures,
                    "queries": self.queries,
                    "themes": self.themes,
                    "bookmarks": self.bookmarks,
                    "user_settings": self.user_settings
                }, indent=2))

                # Write separate dataset records
                for q_name, df_json in self.datasets.items():
                    zf.writestr(f"data/{q_name}.json", df_json)

            with open(zip_path, 'rb') as f:
                raw_zip_data = f.read()

            # Encrypt and Sign zip contents
            secure_contents = encrypt_data(raw_zip_data)

            # Write out custom proprietary .afterday binary file
            with open(filepath, 'wb') as f:
                f.write(secure_contents)

    def load(self, filepath: str):
        with open(filepath, 'rb') as f:
            secure_contents = f.read()

        # Verify and decrypt zip file
        raw_zip_data = decrypt_data(secure_contents)

        import tempfile
        with tempfile.TemporaryDirectory() as tmpdir:
            zip_path = os.path.join(tmpdir, "package.zip")
            with open(zip_path, 'wb') as f:
                f.write(raw_zip_data)

            with zipfile.ZipFile(zip_path, 'r') as zf:
                layout_data = json.loads(zf.read("layout.json").decode('utf-8'))
                self.from_dict(layout_data)

                self.datasets = {}
                for name in zf.namelist():
                    if name.startswith("data/") and name.endswith(".json"):
                        q_name = name[len("data/"):-len(".json")]
                        self.datasets[q_name] = zf.read(name).decode('utf-8')
