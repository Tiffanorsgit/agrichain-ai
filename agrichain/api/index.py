"""Vercel entry point: exposes the FastAPI app as a serverless function."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("AGRICHAIN_DB", "/tmp/agrichain.db")  # the deployed bundle is read-only; /tmp is writable

from app.main import app  # noqa: E402,F401
