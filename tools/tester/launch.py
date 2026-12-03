"""Start the ingestion service (port 8000) and the tester page (port 8080) together; Ctrl+C stops both.

    make try     (or: uv run python -m tools.tester.launch)
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

import uvicorn

REPO = Path(__file__).resolve().parents[2]


def main() -> int:
    service = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
                               cwd=REPO / "services" / "ingestion")
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=1)
                break
            except OSError:
                time.sleep(0.5)
        print("\n  Tester page:  http://localhost:8080\n  Results:      my_test_results/\n")
        if not os.environ.get("NO_BROWSER"):
            webbrowser.open("http://localhost:8080")
        uvicorn.run("tools.tester.app:app", host="127.0.0.1", port=8080, log_level="warning")
    finally:
        service.terminate()
        service.wait(timeout=10)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
