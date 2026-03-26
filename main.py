"""
Main entrypoint for FastAPI server.

Run with: python main.py
"""

import uvicorn
import os

# Try to load .env file if python-dotenv is available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv not installed, skip

from src.api.server import app

if __name__ == "__main__":
    uvicorn.run(
        "src.api.server:app",
        host="0.0.0.0",
        port=8002,
        reload=True,
    )

