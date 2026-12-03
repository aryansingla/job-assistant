# Connect accounts (required before live runs)

## 1. Telegram (apply packs + digests)

1. Open Telegram and chat with [@BotFather](https://t.me/BotFather) → `/newbot` → copy the token.
2. Start a chat with your new bot (press **Start**).
3. Get your chat id from [@userinfobot](https://t.me/userinfobot) (or similar).
4. Put both in `.env`:

```bash
TELEGRAM_BOT_TOKEN=123456:ABC...
TELEGRAM_CHAT_ID=987654321
```

Test:

```bash
python -m jobhunt --test-telegram
```

## 2. Gmail (recruiter emails)

1. Enable 2FA on the Gmail you will send from (recommended: `aryansingla1101@gmail.com`).
2. Create an [App Password](https://myaccount.google.com/apppasswords).
3. Put in `.env`:

```bash
GMAIL_ADDRESS=aryansingla1101@gmail.com
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx
```

Test:

```bash
python -m jobhunt --test-gmail
```

## 3. Apply profile

Edit `profile.yaml` → `applicant` block (phone, LinkedIn, portfolio, sponsorship answers). Already prefilled from your CV.

## 4. Resume

- LaTeX source: `resume/main.tex` (replace with your full Overleaf export anytime).
- Fallback PDF: `AryanSingla_CV.pdf` (already in repo root).
- Generated PDF: `resume/AryanSingla_Resume.pdf` via `python scripts/seed_resume_pdf.py`.

Optional: install MacTeX / BasicTeX for per-job LaTeX keyword boosts. Without LaTeX, the bot reuses the master PDF (still fine for volume).

## 5. GitHub Actions secrets

Repo → Settings → Secrets and variables → Actions:

- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`
- `GMAIL_ADDRESS`
- `GMAIL_APP_PASSWORD`
- `DAILY_APPLY_CAP` (start `40`, ramp to `70`–`80`)
- `DAILY_EMAIL_CAP` (keep `8`)
- `DRY_RUN` (`1` for first scheduled week if you want scan-only)

## Daily habit (you)

- Clear Telegram apply packs (Workday / failed ATS / captcha) — ~20–30 min.
- LinkedIn Easy Apply on the shortlist manually — do **not** automate LinkedIn.
- Interview prep block every day (DSA + system design + Biz2X latency/Redis/SQS stories).
