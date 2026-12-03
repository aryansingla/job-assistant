from __future__ import annotations

import argparse
import os
from pathlib import Path

from dotenv import load_dotenv

from jobhunt.notify.telegram import send_test
from jobhunt.outreach.email import send_self_test
from jobhunt.pipeline import ROOT, run_scan


def main() -> int:
    parser = argparse.ArgumentParser(description="High-volume job hunt scanner / auto-apply")
    parser.add_argument("--dry-run", action="store_true", help="Match and log actions without live apply/email/Telegram API when unset creds")
    parser.add_argument("--bootstrap-seen", action="store_true", help="Mark current matches as seen without applying")
    parser.add_argument("--test-telegram", action="store_true")
    parser.add_argument("--test-gmail", action="store_true")
    parser.add_argument("--boards", type=Path, default=None)
    parser.add_argument("--apply-cap", type=int, default=None, help="Override DAILY_APPLY_CAP for this run")
    args = parser.parse_args()

    load_dotenv(ROOT / ".env")
    if args.apply_cap is not None:
        os.environ["DAILY_APPLY_CAP"] = str(args.apply_cap)

    if args.test_telegram:
        return 0 if send_test() else 1
    if args.test_gmail:
        return 0 if send_self_test() else 1

    return run_scan(dry_run=args.dry_run, bootstrap=args.bootstrap_seen, boards_path=args.boards)


if __name__ == "__main__":
    raise SystemExit(main())
