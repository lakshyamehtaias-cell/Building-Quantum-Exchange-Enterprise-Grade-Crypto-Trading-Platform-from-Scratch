# Quantum Exchange: Enterprise-Grade Crypto Trading Platform

Quantum Exchange is an ultra-low-latency, enterprise-grade crypto trading platform that integrates a high-performance matching engine written in Go with post-quantum cryptographically secured quantitative services written in Python.

## Architecture

The platform consists of two main microservices:

1. **Go Matching Engine (`matching-engine`)**:
   - A high-throughput, low-latency, price-time priority limit order book.
   - Built with Go for superior memory safety, concurrency model, and execution speed.
   - Exposes clean JSON APIs to place orders (BUY/SELL, LIMIT), view current order book status, and check processed trades.

2. **Python Quantum Security Service (`quantum-security`)**:
   - Implements simulation of next-generation Post-Quantum Cryptography (PQC) standards (lattice-based digital signatures).
   - Validates, signs, and secures high-value trading transactions.
   - Exposes a robust JSON API for cryptographic operations, portfolio simulation, and trade safety verification.

---

## Technical Specifications

### Go Matching Engine
- **Language**: Go (Golang)
- **Features**:
  - Double-linked list / sliced order book priority queue.
  - O(1) matching complexity on perfect matches.
  - Native atomic concurrent operations.
  - HTTP REST endpoints for real-time trade execution.

### Python Quantum Security Service
- **Language**: Python 3
- **Framework**: Flask/FastAPI
- **Features**:
  - Lattice-based security key pair generation simulation (Kyber/Dilithium equivalents).
  - PQC signature creation and verification for platform trades.
  - Unit tests via Python `unittest`.

---

## Setup & Running Instructions

### Prerequisites
- Go 1.18+
- Python 3.8+

### 1. Run Go Matching Engine
```bash
cd matching-engine
go run main.go
```
The Go server will start on port `8080`.

### 2. Run Python Quantum Security Service
```bash
cd quantum-security
pip install -r requirements.txt
python3 app.py
```
The Python server will start on port `5000`.
