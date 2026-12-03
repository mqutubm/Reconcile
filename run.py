"""
Launcher script for Reconcile: AI-Based Invoice Reconciliation System.
Runs the unified FastAPI + React server on http://127.0.0.1:8000.
"""

import os
import sys
import webbrowser
import uvicorn


def main():
    print("=" * 70)
    print("  Reconcile: AI-Based Invoice Reconciliation System")
    print("=" * 70)
    print("  Server starting at: http://127.0.0.1:8000")
    print("  Interactive API docs: http://127.0.0.1:8000/docs")
    print("  Press Ctrl+C to stop.")
    print("=" * 70)

    # Launch browser after slight delay
    webbrowser.open("http://127.0.0.1:8000")

    # Run uvicorn server
    uvicorn.run("backend.app.main:app", host="127.0.0.1", port=8000, reload=False)


if __name__ == "__main__":
    main()
