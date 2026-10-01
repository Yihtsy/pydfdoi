#!/usr/bin/env python
"""Compatibility wrapper for the pdfdoi package CLI."""

from __future__ import annotations

import sys
from pathlib import Path

src_dir = Path(__file__).resolve().parent / "src"
if src_dir.exists():
    sys.path.insert(0, str(src_dir))

from pdfdoi.cli import main


if __name__ == "__main__":
    raise SystemExit(main())
