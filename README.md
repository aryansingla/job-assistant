# JobHunt — high-volume application system

Fresh automation for Aryan Singla’s job search: scan Greenhouse / Lever / Ashby / Workday / YC / Wellfound / career pages, score into **India / global remote / US visa** tracks, auto-apply where ATS forms allow, email recruiters (capped), and Telegram-queue the rest.

**Target:** ~70–80 applications/day (ramp from 40) toward **25 LPA India**, **~$100k global remote**, or **US visa-sponsored** roles.

## Quick start

```bash
cd JobsAutomation
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill Telegram + Gmail — see SETUP.md

python scripts/seed_resume_pdf.py
python -m jobhunt --test-telegram
python -m jobhunt --test-gmail

# Preview matches + dry actions (no live ATS submit if DRY_RUN=1)
python -m jobhunt --dry-run

# First live day: mark current openings as seen so you are not flooded
python -m jobhunt --bootstrap-seen

# Live run
DRY_RUN=0 DAILY_APPLY_CAP=40 python -m jobhunt
```

## Source coverage (honest)

| Source | How we get jobs | “All jobs”? |
| --- | --- | --- |
| **Y Combinator (Work at a Startup)** | Live Algolia `isHiring=true` (~1.4k companies) + each company’s WAAS jobs page | **Yes — full hiring directory each scan** (`scan.yc_directory`) |
| Greenhouse / Lever / Ashby | Public board APIs via `boards.yaml` (~10k boards) | All boards we know; not every company on earth |
| Wellfound | Per-company HTML only | **No** — Cloudflare Turnstile blocks directory scrape |
| Naukri / LinkedIn | — | **No** — login + ToS; apply manually from Telegram shortlist |
| Workday / career pages | Best-effort | Partial |

`boards.yaml` is an ATS board directory (mostly Greenhouse/Lever/Ashby). It is **not** the YC source of truth anymore — YC is fetched live. Refresh ATS YC slugs optionally with:

```bash
python scripts/sync_yc_boards.py
```

## How volume works

| Channel | Daily target | Notes |
| --- | --- | --- |
| Greenhouse / Lever / Ashby auto-apply | 55–65 | Deduped in SQLite; capped by `DAILY_APPLY_CAP` |
| Telegram apply packs | 10–15 | Workday / captcha / failed auto-apply / YC links |
| Recruiter Gmail | 5–10 | Only when posting exposes a non-generic email |

LinkedIn / Naukri are **not** scraped (login + ToS). Spend 20–30 min/day Easy Applying from the Telegram shortlist.

## Config

- `boards.yaml` — ~10k company boards
- `profile.yaml` — skills, role filters, applicant answers, salary floors
- `config.yaml` — caps, paths, auto-apply sources
- `data/jobs.db` — seen / applied / emailed audit log (local; not committed)

## CLI

```bash
python -m jobhunt --dry-run
python -m jobhunt --bootstrap-seen
python -m jobhunt --apply-cap 70
python -m jobhunt --test-telegram
python -m jobhunt --test-gmail
```

## GitHub Actions

Workflow `.github/workflows/scan.yml` runs **4× daily** (approx 8:30, 12:30, 17:30, 21:30 IST). Set secrets per [SETUP.md](SETUP.md). Start with `DRY_RUN=1` or `DAILY_APPLY_CAP=40`, then ramp.

## Strategy reminder

Tooling = volume. Closing 25 LPA / $100k in ~1 month also needs referrals + daily interview prep. Deep-tailor resumes only for companies that reply.
