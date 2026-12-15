-- Sellbird Radar MVP - Initial Supabase (PostgreSQL) Schema 
-- Edit by: Dũng

-- ============================================================================
-- 1. companies: One row per normalized company domain
-- ============================================================================
CREATE TABLE IF NOT EXISTS companies (
    company_id TEXT PRIMARY KEY,
    company_name TEXT NOT NULL,
    normalized_domain TEXT NOT NULL UNIQUE,
    official_url TEXT NOT NULL,
    verification_status TEXT NOT NULL DEFAULT 'unverified'
        CHECK (verification_status IN ('verified', 'unverified')),
    verification_reason TEXT,
    industry TEXT,
    location TEXT,
    discovery_source TEXT,
    discovery_query TEXT,
    source_url TEXT,
    first_discovered_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_scanned_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_companies_verification_status
    ON companies (verification_status);

-- ============================================================================
-- 2. website_pages: Crawled & cleaned public pages per company
-- ============================================================================
CREATE TABLE IF NOT EXISTS website_pages (
    page_id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL REFERENCES companies (company_id) ON DELETE CASCADE,
    url TEXT NOT NULL,
    canonical_url TEXT NOT NULL,
    page_title TEXT NOT NULL DEFAULT '',
    clean_text TEXT NOT NULL DEFAULT '',
    section_heading TEXT,
    content_hash TEXT NOT NULL DEFAULT '',
    page_type TEXT NOT NULL DEFAULT 'other'
        CHECK (page_type IN ('training', 'news', 'careers', 'products', 'about', 'other')),
    language TEXT NOT NULL DEFAULT 'unknown'
        CHECK (language IN ('vi', 'en', 'mixed', 'unknown')),
    published_at TIMESTAMPTZ,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    http_status INTEGER,
    crawl_status TEXT NOT NULL DEFAULT 'ok'
        CHECK (crawl_status IN (
            'ok', 'blocked_robots', 'challenge', 'js_rendered_skipped',
            'non_html', 'too_large', 'http_error', 'unsafe_url', 'timeout', 'error'
        )),
    crawl_error TEXT,
    low_context BOOLEAN NOT NULL DEFAULT FALSE,
    discovered_attachments JSONB NOT NULL DEFAULT '[]'::jsonb,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_website_pages_company_canonical UNIQUE (company_id, canonical_url)
);

CREATE INDEX IF NOT EXISTS idx_website_pages_company_id
    ON website_pages (company_id);

CREATE INDEX IF NOT EXISTS idx_website_pages_content_hash
    ON website_pages (company_id, content_hash);

-- ============================================================================
-- 3. scan_runs: Execution history for each pipeline batch run
-- ============================================================================
CREATE TABLE IF NOT EXISTS scan_runs (
    scan_run_id TEXT PRIMARY KEY,
    trigger_type TEXT NOT NULL DEFAULT 'manual'
        CHECK (trigger_type IN ('manual', 'scheduled')),
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'running', 'completed', 'partial', 'failed')),
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMPTZ,
    companies_attempted INTEGER NOT NULL DEFAULT 0,
    companies_succeeded INTEGER NOT NULL DEFAULT 0,
    companies_failed INTEGER NOT NULL DEFAULT 0,
    pages_crawled INTEGER NOT NULL DEFAULT 0,
    pages_processed INTEGER NOT NULL DEFAULT 0,
    pages_unchanged INTEGER NOT NULL DEFAULT 0,
    pages_js_skipped INTEGER NOT NULL DEFAULT 0,
    signals_count INTEGER NOT NULL DEFAULT 0,
    error_summary TEXT,
    usage_metadata JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_scan_runs_started_at
    ON scan_runs (started_at DESC);

-- ============================================================================
-- 4. scan_run_companies: Per-company checkpoint & fault isolation per run
--    Backs CheckpointStore in app/pipeline/orchestrator.py
-- ============================================================================
CREATE TABLE IF NOT EXISTS scan_run_companies (
    scan_run_id TEXT NOT NULL REFERENCES scan_runs (scan_run_id) ON DELETE CASCADE,
    company_id TEXT NOT NULL REFERENCES companies (company_id) ON DELETE CASCADE,
    normalized_domain TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'completed'
        CHECK (status IN ('completed', 'partial', 'failed', 'skipped')),
    pages_crawled INTEGER NOT NULL DEFAULT 0,
    pages_processed INTEGER NOT NULL DEFAULT 0,
    pages_unchanged INTEGER NOT NULL DEFAULT 0,
    pages_js_skipped INTEGER NOT NULL DEFAULT 0,
    error TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (scan_run_id, company_id)
);

CREATE INDEX IF NOT EXISTS idx_scan_run_companies_status
    ON scan_run_companies (scan_run_id, status);

-- ============================================================================
-- 5. training_signals: Detected training-demand signals with evidence
-- ============================================================================
CREATE TABLE IF NOT EXISTS training_signals (
    signal_id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL REFERENCES companies (company_id) ON DELETE CASCADE,
    page_id TEXT NOT NULL REFERENCES website_pages (page_id) ON DELETE CASCADE,
    scan_run_id TEXT REFERENCES scan_runs (scan_run_id) ON DELETE SET NULL,
    intent TEXT NOT NULL,
    topics JSONB NOT NULL DEFAULT '[]'::jsonb,
    evidence_quote TEXT NOT NULL,
    evidence_hash TEXT NOT NULL,
    score INTEGER CHECK (score >= 0 AND score <= 100),
    confidence TEXT,
    signal_status TEXT NOT NULL DEFAULT 'needs_review',
    rule_version TEXT,
    score_explanation JSONB NOT NULL DEFAULT '{}'::jsonb,
    detected_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_training_signals_dedup UNIQUE (company_id, page_id, intent, evidence_hash)
);

CREATE INDEX IF NOT EXISTS idx_training_signals_company_score
    ON training_signals (company_id, score DESC);

CREATE INDEX IF NOT EXISTS idx_training_signals_detected_at
    ON training_signals (detected_at DESC);
