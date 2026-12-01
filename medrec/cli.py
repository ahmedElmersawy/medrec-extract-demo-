"""Command-line entry point: `python -m medrec.cli <command>`.

Commands are added milestone by milestone; `run` and `eval` arrive in milestone 3.
"""

from __future__ import annotations

import argparse
import os
import sys

from dotenv import load_dotenv

from medrec import REPO_ROOT

PROVIDER_KEYS = {
    "anthropic (required)": ["ANTHROPIC_API_KEY"],
    "azure (optional)": ["AZURE_DOCINTEL_ENDPOINT", "AZURE_DOCINTEL_KEY"],
    "google (optional)": ["GOOGLE_APPLICATION_CREDENTIALS", "GOOGLE_DOCAI_PROJECT_ID", "GOOGLE_DOCAI_PROCESSOR_ID"],
    "textract (optional)": ["AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"],
}


def check_keys() -> int:
    """Report which providers are configured. Prints names only, never values."""
    load_dotenv(REPO_ROOT / ".env")
    missing_required = False
    for provider, keys in PROVIDER_KEYS.items():
        ok = all(os.environ.get(k) for k in keys)
        print(f"  {'OK ' if ok else '-- '} {provider}: {'configured' if ok else 'not configured'}")
        if not ok and "required" in provider:
            missing_required = True
    if missing_required:
        print("ANTHROPIC_API_KEY is not set: copy .env.example to .env and add it (dry runs still work).")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="medrec")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check-keys", help="show which providers are configured")
    args = ap.parse_args(argv)
    if args.cmd == "check-keys":
        return check_keys()
    return 1


if __name__ == "__main__":
    sys.exit(main())
