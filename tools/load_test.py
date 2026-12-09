"""Load test of the ingestion service: made-up files only, never held documents.

    INTERNAL_API_KEY=... LOAD_URL=http://127.0.0.1:8000 .venv/bin/python tools/load_test.py
"""
import csv
import os
import random
import statistics
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
URL = os.environ.get("LOAD_URL", "http://127.0.0.1:8000") + "/api/v1/ai/ingest-upload"
KEY = os.environ["INTERNAL_API_KEY"]
rows = [r for r in csv.DictReader(open(ROOT / "downloaded_test_data/TEST_PLAN.csv"))
        if r["split"] == "dev" and r["held"] != "yes" and r["origin"].startswith("synthetic")]
random.seed(7)
files = [(r["route"], (ROOT / r["file"]).read_bytes(), Path(r["file"]).name) for r in rows if (ROOT / r["file"]).exists()]
print(f"{len(files)} made-up files; routes:", sorted({f[0] for f in files}))


def one(item):
    route, data, name = item
    t = time.perf_counter()
    try:
        r = httpx.post(URL, files={"file": (name, data)}, headers={"X-Internal-API-Key": KEY}, timeout=120)
        code = r.status_code
    except Exception as e:  # noqa: BLE001
        code = type(e).__name__
    return route, code, time.perf_counter() - t, len(data)


def rss_mb():
    out = subprocess.run(["ps", "-axo", "rss,command"], capture_output=True, text=True).stdout
    return round(sum(int(l.split()[0]) for l in out.splitlines()[1:] if "uvicorn" in l) / 1024)


for conc in (1, 4, 8, 16):
    batch = random.sample(files, min(len(files), 40 * max(1, conc // 2)))
    t0 = time.perf_counter()
    with ThreadPoolExecutor(conc) as pool:
        res = list(pool.map(one, batch))
    wall = time.perf_counter() - t0
    lat = sorted(x[2] for x in res)
    codes = {}
    for _, c, _, _ in res:
        codes[c] = codes.get(c, 0) + 1
    print(f"concurrency {conc:2d}: {len(res)} files in {wall:5.1f}s = {len(res) / wall * 60:6.0f} files/min | "
          f"p50 {statistics.median(lat):.2f}s p95 {lat[int(0.95 * len(lat)) - 1]:.2f}s max {lat[-1]:.2f}s | "
          f"HTTP {codes} | memory {rss_mb()} MB")

slow = {}
for route, c, s, _ in res:
    slow.setdefault(route, []).append(s)
print("by route (last round, median s):", {k: round(statistics.median(v), 2) for k, v in sorted(slow.items())})
