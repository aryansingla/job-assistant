# Aryan Job Assistant

**Live site:** https://aryansingla.github.io/job-assistant/

You do **not** search for jobs. The bot scans ATS boards + full YC hiring directory against your `prefs.yaml` prompt, then:

1. Publishes today’s matched jobs on the website (Apply buttons)
2. Emails recruiters on your behalf (Gmail, capped)
3. Optionally merges Wellfound/Naukri jobs from **your logged-in Mac browser** into the same list

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # Gmail + Telegram
python -m jobhunt --dry-run
# opens/updates web/public/data/today.json → redeploy gh-pages to refresh site
```

## Wellfound / Naukri (same list, your login on this Mac)

```bash
pip install playwright && playwright install chromium
python scripts/local_browser_jobs.py --wellfound --naukri --headed
```

## Preference prompt

Edit `prefs.yaml` (India 25 LPA / remote $100k / US visa / YC). Site prefs page mirrors it.
