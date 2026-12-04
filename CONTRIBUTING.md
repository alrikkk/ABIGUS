# Contributing to ABIGUS

Thank you for contributing to ABIGUS. Please keep changes focused, well-tested, and aligned with the project's byte-exact integrity guarantees.

## Development Setup

1. Create and activate the backend virtual environment:
   ```bash
   cd backend
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Install frontend dependencies:
   ```bash
   cd frontend
   npm install
   ```

## Running Verification Locally

- Backend tests:
  ```bash
  cd backend
  source .venv/bin/activate
  python -m pytest -v
  ```
- Frontend typecheck, lint, and build:
  ```bash
  cd frontend
  npm run lint
  npm run build
  ```

## Adding a New Carrier Engine

1. Implement `encode_to_<carrier>(container: bytes) -> bytes` and `decode_from_<carrier>(data: bytes) -> bytes` in `backend/app/engines/<carrier>_engine.py`.
2. Preserve containers byte-for-byte using an explicit length prefix so alignment padding is never returned on decode.
3. Register a `CarrierSpec` in `backend/app/engines/registry.py` with a magic-byte `detect` predicate.
4. Add unit tests for round-trips, odd/binary inputs, header validation, truncation, and corrupted containers in `backend/tests/`.

## Repository Hygiene

- Keep production modules and pytest files separate (`backend/app/` vs `backend/tests/`).
- Never commit `.venv/`, `node_modules/`, `__pycache__/`, `.pytest_cache/`, `dist/`, `.env`, or sample user uploads.
- Do not weaken validation or disable tests to make checks pass.
