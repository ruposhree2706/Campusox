"""Convenience launcher for the FastAPI backend."""

import os
import uvicorn

from src.core.env import load_env

load_env()

if __name__ == "__main__":
    host = os.environ.get("CAMPUS_HOST", "127.0.0.1")
    port = int(os.environ.get("CAMPUS_PORT", "8000"))
    uvicorn.run("src.api.main:app", host=host, port=port, reload=True)
