
# MCNA B2B Training Demand Radar

MCNA Radar is a Sellbird extension that discovers public business signals
indicating potential demand for corporate training.

It supports:
- Public web search for AI, ChatGPT, Power BI, Power Automate, automation,
  data analytics, RPA and Copilot training demand.
- A persistent SQLite review queue.
- Telegram admin approval or rejection per discovered URL.
- Supabase storage for approved leads only.
- SMTP delivery of the MCNA introduction email and portfolio PDF.

## Architecture

- Sellbird remains the underlying platform and shared Python package.
- `mcna_radar/` contains the MCNA-specific worker.
- SQLite stores the review queue and rejected URL markers.
- Supabase stores approved leads and email delivery status.
- Telegram is the admin review interface.

A rejected URL is not sent to Supabase and is not presented again.
Other URLs belonging to the same company remain independently reviewable.

## Required environment

Configure these variables:

- `SERPER_API_KEY`
- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY`
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`
- `TELEGRAM_ADMIN_IDS`
- `SMTP_HOST`
- `SMTP_PORT`
- `SMTP_USERNAME`
- `SMTP_PASSWORD`
- `SMTP_FROM`
- `MCNA_PORTFOLIO_PATH`
- `MCNA_DATABASE_PATH`

Optional scan and email settings are documented in `.env.example`.

Never expose the Supabase service role key in frontend code or public files.

## Local setup

Install the project:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

Create `.env` from `.env.example` and configure the required values.

Check the queue:

```bash
python -m mcna_radar status
```

Run a scan:

```bash
python -m mcna_radar scan
```

Start the Telegram bot:

```bash
python -m mcna_radar bot
```

Run the continuous worker:

```bash
python -m mcna_radar run
```

## Supabase

Run the MCNA SQL migration once in the Supabase SQL Editor.

The worker must use the Supabase service role key on the server only.

Only approved leads are written to `mcna_leads`.
Email delivery status is tracked as `pending`, `sending`, `sent`,
`failed` or `uncertain`.

Do not automatically retry `sending` or `uncertain` emails.
A worker crash during SMTP delivery may leave the result ambiguous.

## Render deployment

Deploy as a Background Worker using `render.yaml` and `Dockerfile.mcna`.

Attach a persistent disk at:

```text
/app/data
```

Use these paths:

```text
MCNA_DATABASE_PATH=/app/data/mcna_radar.sqlite3
MCNA_PORTFOLIO_PATH=/app/data/mcna-portfolio.pdf
```

Upload the portfolio PDF to the persistent disk after deployment.
Do not rely on a PDF copied into the Docker image under `/app/data`,
because the mounted disk hides the image directory contents.

Run only one worker against a given SQLite database.

## Admin workflow

1. The worker discovers a public URL and adds a pending review.
2. Telegram sends the item to the configured admin group.
3. An admin approves or rejects that URL.
4. Rejection records the URL locally and does not create a Supabase lead.
5. Approval saves the lead to Supabase.
6. The worker claims email delivery and sends the MCNA email with portfolio.
7. The final email status is recorded in Supabase.

Each URL is reviewed independently. Rejecting one URL does not blacklist
the entire company.

## Operational safety

- Back up the persistent SQLite disk.
- Keep the Supabase service role key private.
- Do not run multiple workers against the same SQLite file.
- Investigate `sending` and `uncertain` statuses manually before retrying.
- Verify SMTP delivery and Telegram callbacks during initial deployment.
