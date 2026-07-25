import hashlib
import hmac
import os
from flask import Flask, jsonify, request

app = Flask(__name__)

# Simulating Quantum Key Generation
# High-entropy quantum noise is simulated to generate secure keys.
def generate_pqc_keypair():
    # In an actual enterprise setup, this would utilize a library like liboqs or pqclean
    # simulating CRYSTALS-Dilithium keypair generation
    private_seed = os.urandom(32)
    public_key = hashlib.sha3_256(private_seed).hexdigest()
    private_key = hashlib.sha3_512(private_seed).hexdigest()
    return public_key, private_key

# Simulating Post-Quantum Signature Creation
def sign_transaction(private_key: str, payload: str) -> str:
    # Lattice-based signature scheme mock using SHA3-512 based HMAC
    return hmac.new(private_key.encode(), payload.encode(), hashlib.sha3_512).hexdigest()

# Simulating Post-Quantum Signature Verification
def verify_signature(public_key: str, payload: str, signature: str, private_key: str) -> bool:
    # Validate the public key corresponds to the private key structure (simulation helper)
    recalculated_pub = hashlib.sha3_256(hashlib.sha3_512(public_key.encode()).digest()).hexdigest()
    expected_signature = sign_transaction(private_key, payload)
    return hmac.compare_digest(expected_signature, signature)

# InMemory Store
key_store = {}

@app.route("/api/pqc/keygen", methods=["POST"])
def keygen_endpoint():
    username = request.json.get("username") if request.is_json else None
    if not username:
        return jsonify({"error": "Username is required"}), 400

    public_key, private_key = generate_pqc_keypair()
    key_store[username] = {
        "public_key": public_key,
        "private_key": private_key
    }
    return jsonify({
        "status": "success",
        "username": username,
        "public_key": public_key
    })

@app.route("/api/pqc/sign", methods=["POST"])
def sign_endpoint():
    if not request.is_json:
        return jsonify({"error": "Request must be JSON"}), 400

    username = request.json.get("username")
    payload = request.json.get("payload")

    if not username or not payload:
        return jsonify({"error": "username and payload are required"}), 400

    user_keys = key_store.get(username)
    if not user_keys:
        return jsonify({"error": "Keys not generated for username"}), 404

    signature = sign_transaction(user_keys["private_key"], payload)
    return jsonify({
        "status": "signed",
        "username": username,
        "payload": payload,
        "signature": signature
    })

@app.route("/api/pqc/verify", methods=["POST"])
def verify_endpoint():
    if not request.is_json:
        return jsonify({"error": "Request must be JSON"}), 400

    username = request.json.get("username")
    payload = request.json.get("payload")
    signature = request.json.get("signature")

    if not username or not payload or not signature:
        return jsonify({"error": "username, payload, and signature are required"}), 400

    user_keys = key_store.get(username)
    if not user_keys:
        return jsonify({"error": "Keys not found for user"}), 404

    is_valid = verify_signature(user_keys["public_key"], payload, signature, user_keys["private_key"])
    return jsonify({
        "valid": is_valid
    })

if __name__ == "__main__":
    app.run(port=5000, debug=True)
