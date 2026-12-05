"""Shared configuration for ingestion, CLI, and the web app."""

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
DEMO_PDF = ROOT / "data" / "sample_policy.pdf"
MAX_QUESTION_LENGTH = 1000


def configured_path(name, default):
    return ROOT / Path(os.getenv(name) or default).expanduser()


def gemini_key():
    key = (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()
    return None if key in {"", "your_gemini_api_key_here"} else key
