import unittest
import json
from app import app, key_store, generate_pqc_keypair, sign_transaction, verify_signature

class TestQuantumSecurity(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True
        key_store.clear()

    def test_keypair_generation(self):
        pub, priv = generate_pqc_keypair()
        self.assertIsNotNone(pub)
        self.assertIsNotNone(priv)
        self.assertEqual(len(pub), 64) # SHA3-256 output length in hex
        self.assertEqual(len(priv), 128) # SHA3-512 output length in hex

    def test_sign_and_verify(self):
        pub, priv = generate_pqc_keypair()
        payload = "trade-id-123:BUY:BTC/USDT:10.0"
        signature = sign_transaction(priv, payload)
        self.assertIsNotNone(signature)
        self.assertEqual(len(signature), 128) # SHA3-512 based signature hash

        # Valid Verification
        valid = verify_signature(pub, payload, signature, priv)
        self.assertTrue(valid)

        # Invalid verification check with tampered payload
        invalid_payload = "trade-id-123:BUY:BTC/USDT:100.0"
        self.assertFalse(verify_signature(pub, invalid_payload, signature, priv))

    def test_keygen_endpoint(self):
        response = self.app.post('/api/pqc/keygen',
                                 data=json.dumps({'username': 'quantum_trader'}),
                                 content_type='application/json')
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['username'], 'quantum_trader')
        self.assertIn('public_key', data)

    def test_sign_and_verify_endpoints(self):
        # 1. Keygen
        self.app.post('/api/pqc/keygen',
                      data=json.dumps({'username': 'alice'}),
                      content_type='application/json')

        # 2. Sign
        payload = "order:BUY:ETH:1.5"
        sign_resp = self.app.post('/api/pqc/sign',
                                 data=json.dumps({'username': 'alice', 'payload': payload}),
                                 content_type='application/json')
        sign_data = json.loads(sign_resp.data)
        self.assertEqual(sign_resp.status_code, 200)
        self.assertEqual(sign_data['status'], 'signed')
        signature = sign_data['signature']

        # 3. Verify
        verify_resp = self.app.post('/api/pqc/verify',
                                   data=json.dumps({
                                       'username': 'alice',
                                       'payload': payload,
                                       'signature': signature
                                   }),
                                   content_type='application/json')
        verify_data = json.loads(verify_resp.data)
        self.assertEqual(verify_resp.status_code, 200)
        self.assertTrue(verify_data['valid'])

if __name__ == '__main__':
    unittest.main()
