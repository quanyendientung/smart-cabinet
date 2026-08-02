# Smart Cabinet Edge Controller

## Version 1.0.0

Python-based edge controller for the Smart Cabinet system.

## Quick Start

```bash
# Install dependencies
pip install -e .

# Run with mock hardware
python run_app.py --mock-hal

# Health check
python run_app.py --mock-hal --health-check
```

## Architecture

```
smart_cabinet/
├── domain/           # Business entities and logic
├── application/      # Use cases
├── infrastructure/   # Database, encryption
├── hardware/        # HAL adapters
├── ai/              # Face recognition
├── ui/              # PySide6 interface
└── run_app.py       # Entry point
```

## Features

- Face Recognition with Liveness Detection
- RFID Authentication
- Role-Based Access Control
- Two-Person Rule for Controlled Substances
- Immutable Audit Logging
- Offline Operation Support
- HIS Integration Ready

## Development

```bash
# Install dev dependencies
pip install -r requirements-dev.txt

# Run tests
pytest tests/ -v

# Lint
ruff check .
```
