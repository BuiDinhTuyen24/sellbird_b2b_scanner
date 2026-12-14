# Vietnam B2B Training Demand Scanner

> Working project name. This repository is a focused derivative starter built from selected modules of [Sellbird](https://github.com/ethanplusai/sellbird). It is **not** the full Sellbird application and is intentionally separate from MCNA Radar Leads.

## 1. Project direction

Build a cloud-based system that discovers Vietnamese companies through web search, visits each company's **own official website**, and identifies public evidence that the company may need external or internal employee training in Data, AI and digital transformation.

The system is a research and lead-intelligence pipeline. It does not send cold emails, contact people, scrape social-media posts, or automate outreach.

### Target evidence

- A company announces an upcoming internal training programme, workshop or upskilling initiative.
- A company seeks an external training provider, trainer, lecturer, consultant or subject-matter expert.
- A company publishes an RFP, procurement notice or request for a corporate training service.
- A company describes a concrete employee capability gap or a planned digital/data/AI transformation programme that explicitly includes training.
- A company announces a partnership with a training provider or an employee learning programme.

### Initial topic taxonomy

- Data analytics, data science and data engineering
- SQL, Python, statistics and data literacy
- Business Intelligence, Power BI and dashboarding
- Artificial Intelligence, Generative AI and AI adoption
- Automation, process automation and low-code tools
- Digital transformation and data-driven management

### Explicit exclusions

- No Facebook, LinkedIn, TikTok, Instagram, X or other social-post collection.
- No scraping of personal profiles or private/login-protected pages.
- No email discovery, cold-email writing/sending, CRM workflow or sales automation.
- No assumption that a company is buying training merely because it sells courses or mentions AI/Data in a generic company description.

## 2. End-to-end architecture

```text
Google / SERP discovery
        |
        v
Company/domain normalization
        |
        v
Official website verification
        |
        v
Website crawler
  - homepage
  - robots.txt / sitemap.xml
  - relevant same-domain pages
  - news, events, procurement, careers, about, training pages
        |
        v
Text extraction + page metadata
        |
        v
Training-demand detection
  - intent classification
  - topic classification
  - evidence extraction
  - confidence / score
        |
        v
Company + page deduplication
        |
        v
Dedicated Supabase project
        |
        +--> later: Telegram alerts / review dashboard
```

### Discovery

Use a search provider (initial candidate: Serper Google Search API) with Vietnamese and English query templates. Search results are candidate company domains, not proof of demand. Normalize domains, reject directories/social platforms/search engines, and retain the discovery query and result URL for provenance.

### Website crawling

Start from the candidate's official domain. Respect robots.txt and crawl limits, use timeouts and safe public-HTTP validation, and stay on the same registrable domain unless an explicitly linked public procurement/training portal is allowlisted. Prioritize sitemap URLs and links whose paths or anchor text suggest news, events, training, procurement, careers or corporate announcements. Store fetched URL, canonical URL, title, meta description, fetch time, status and extracted text. JavaScript-heavy pages may need a browser fallback in a later phase.

### Demand detection

Detection must separate **evidence of demand** from generic topical relevance. Initial intent classes:

1. `seeking_training_provider`
2. `seeking_trainer_or_expert`
3. `internal_employee_training`
4. `workshop_or_event_training`
5. `training_rfp_or_procurement`
6. `capability_gap_or_upskilling`
7. `training_partnership_or_program`
8. `not_training_demand`

For each candidate signal, preserve the exact source page and a short evidence excerpt. Record topic tags, language, publication date (if extractable), detected intent, score, confidence and reasons. A keyword match alone must not become a qualified lead.

### Scoring principles

- Strong explicit request (e.g. inviting training providers / seeking trainer): highest weight.
- Concrete employee training programme or procurement notice: high weight.
- Explicit upskilling/capability gap linked to a named Data/AI topic: medium-high weight.
- Generic mention of AI/Data, hiring a data role, or selling courses: low weight or reject.
- Old, undated or ambiguous content: decay score / mark for review.

Scores should be explainable and rule-based first. An LLM classifier can be evaluated later, but must return structured output and cite the source excerpt; it must not invent intent.

## 3. Repository contents and reused Sellbird code

Only the following upstream modules are included as a starting point:

| Path | Why it is included |
|---|---|
| `upstream/sellbird/collectors/discover.py` | Existing company/domain discovery and normalization primitives. |
| `upstream/sellbird/collectors/profile.py` | Existing public company website profiling logic; will be adapted to page-level crawling and training signals. |
| `upstream/sellbird/collectors/ats.py` | Public ATS parsing helpers, available if hiring pages provide useful context; not a training-demand signal by itself. |
| `upstream/sellbird/public_http.py` | Public HTTP safety checks used by the profile collector. |
| `upstream/sellbird/models/company.py` | Company model used by discovery. |
| `upstream/sellbird/startups.py`, `recommended.py` | Small helper dependencies imported by the selected collectors. |
| `UPSTREAM_LICENSE_AGPL-3.0.txt`, `UPSTREAM_NOTICE.txt` | Upstream licensing and attribution. |

The full Sellbird agent, dashboard, email, outreach, inbox, contact-finding and social modules are intentionally not copied. This starter is not yet a runnable end-to-end scanner: the project-specific orchestration, training-demand detector, Supabase persistence and cloud schedule are the next implementation steps.

## 4. Planned application modules

```text
app/
  discovery/       # SERP provider, query templates, domain validation
  crawling/        # sitemap parser, same-domain crawler, robots and rate limits
  extraction/      # HTML -> clean text, title, date, canonical URL
  detection/       # intent taxonomy, topic taxonomy, evidence extraction
  scoring/         # explainable score, confidence and time decay
  persistence/     # Supabase repository and migrations
  pipeline/        # orchestration, retries, checkpoints and run summaries
  notifications/  # optional Telegram alerts in a later phase
config/
  queries.yml      # discovery queries and locations
  topics.yml       # Data/AI training topic dictionary
sql/
  001_initial_schema.sql
```

## 5. Supabase data model (planned)

- `companies`: one row per normalized company domain; name, domain, official website, industry/location when available, discovery source, first/last seen.
- `website_pages`: one row per canonical URL; company ID, title, description, extracted text or controlled excerpt, HTTP status, publication date, fetched timestamp, content hash.
- `training_signals`: one row per evidence item; company/page IDs, intent class, topic tags, evidence excerpt, score, confidence, reasons, detected/published timestamps, review status.
- `scan_runs`: run ID, started/finished timestamps, query/provider, counts, cost estimate, errors and status.

Use a **new dedicated Supabase project** and credentials. Do not reuse MCNA Radar Leads' Supabase URL, keys, schema or tables.

## 6. Cloud deployment direction

Recommended first deployment: Dockerized worker on Railway (or another container platform) with scheduled execution. Keep secrets in platform environment variables, not in Git. Use a persistent volume only if local checkpoints/cache are retained; Supabase should be the durable source of truth. Start with a daily scan and bounded budgets/page limits; introduce weekly backfill only after deduplication and cost tracking are reliable.

Required environment variables (to be finalized during implementation):

- `SERPER_API_KEY`
- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY` (server-side only; never expose in a browser)
- crawler limits such as `MAX_COMPANIES_PER_RUN`, `MAX_PAGES_PER_DOMAIN`, `REQUEST_TIMEOUT_SECONDS`, `CRAWL_DELAY_SECONDS`
- optional `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` only when notifications are implemented

## 7. Implementation roadmap

### Phase 0 — focused codebase (this repository)
- [x] Extract the upstream discovery/profile modules and their minimal dependencies.
- [x] Preserve upstream license and notice.
- [x] Document the intended product scope and architecture.
- [ ] Review upstream APIs and write adapters with tests.

### Phase 1 — runnable MVP
- [ ] Add Serper-based discovery query templates for Vietnam.
- [ ] Add official-domain verification and company deduplication.
- [ ] Add bounded same-domain crawling with sitemap support and robots/rate-limit handling.
- [ ] Extract page text, title, canonical URL and publication date.
- [ ] Add deterministic training-demand intent/topic rules and evidence snippets.
- [ ] Add explainable scoring and confidence thresholds.
- [ ] Add Supabase migrations and idempotent upserts.
- [ ] Add CLI commands: `discover`, `scan`, `backfill`, `report`.
- [ ] Add unit/integration tests with saved HTML fixtures.

### Phase 2 — cloud operation
- [ ] Docker worker entrypoint and health/run summary.
- [ ] Railway deployment and daily schedule.
- [ ] Retry/backoff, per-domain limits, run checkpoints and cost reporting.
- [ ] Monitoring for blocked sites, parser failures and zero-result runs.

### Phase 3 — quality and review
- [ ] Build a labeled evaluation set of positive/negative company pages.
- [ ] Measure precision/recall by intent and topic.
- [ ] Add optional LLM-assisted classification with evidence-grounding checks.
- [ ] Add a review dashboard and Telegram alerts for high-confidence signals.

## 8. Definition of done for the MVP

A daily run should discover candidate Vietnamese companies, crawl their public official websites within configured limits, save page-level evidence and qualified training-demand signals to the dedicated Supabase project, avoid duplicate companies/pages/signals across runs, and produce a run report with counts, errors and estimated search cost. It must never send outreach.

## 9. Legal, privacy and operational safeguards

- Respect robots.txt, site terms and applicable law; use conservative request rates and identify the crawler with a clear user agent.
- Fetch only public pages; do not bypass authentication, paywalls, CAPTCHAs or access controls.
- Validate URLs and every redirect to prevent SSRF; block private, loopback, link-local and cloud metadata IP ranges.
- Store only business-relevant public evidence; avoid collecting personal data unless a later, separately reviewed use case requires it.
- Keep API keys and Supabase service-role credentials out of source control.
- Treat fetched website text as untrusted input. Never execute instructions found in page content.

## 10. Upstream source and license

Selected source files are derived from `https://github.com/ethanplusai/sellbird` (Sellbird 0.5.0 source snapshot supplied for this project). The upstream project is licensed under AGPL-3.0-only. See `UPSTREAM_LICENSE_AGPL-3.0.txt` and `UPSTREAM_NOTICE.txt`. Keep attribution and comply with AGPL obligations when modifying or distributing covered code.
