import sys
from pathlib import Path

# Allow running `uvicorn main:app` from repository root (e.g. Render, Railway, Docker)
BACKEND_DIR = Path(__file__).resolve().parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402, F401
