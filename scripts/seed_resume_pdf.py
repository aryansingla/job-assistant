#!/usr/bin/env python3
"""Ensure resume/AryanSingla_Resume.pdf exists (compile LaTeX or copy CV fallback)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from jobhunt.apply.resume import ensure_master_pdf  # noqa: E402
import yaml  # noqa: E402


def main() -> int:
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8")) or {}
    path = ensure_master_pdf(cfg)
    print(f"Resume PDF ready: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
