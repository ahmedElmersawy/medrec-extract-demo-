"""Shared core of the Medical Records extraction demo: parsing, catalog, text-layer check, costs, eval.

Demo with synthetic data. Not for clinical use.
"""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = REPO_ROOT / "config"
