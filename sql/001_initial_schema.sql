-- Sellbird Radar MVP - Initial Supabase (PostgreSQL) Schema
-- Task: D04 (Owner: Dung | Reviewer: Phuoc, Hai, Tuyen)
-- Aligned with: app/contracts.py, app/detection/schema.py, app/pipeline/orchestrator.py, docs/T02 & T03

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
-- 2. website_pages: Crawled & cleaned public pages + Detection checkpoint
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
    chunk_layout_hash TEXT,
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
    truncated BOOLEAN NOT NULL DEFAULT FALSE,
    unprocessed_char_count INTEGER NOT NULL DEFAULT 0,
    processing_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (processing_status IN (
            'pending', 'processed', 'partial_truncated',
            'classified', 'skipped_unchanged', 'failed'
        )),
    detection_version TEXT,
    processing_key TEXT,
    detection_output JSONB,
    discovered_attachments JSONB NOT NULL DEFAULT '[]'::jsonb,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_website_pages_company_canonical UNIQUE (company_id, canonical_url)
);

CREATE INDEX IF NOT EXISTS idx_website_pages_company_id
    ON website_pages (company_id);

CREATE INDEX IF NOT EXISTS idx_website_pages_checkpoint
    ON website_pages (company_id, content_hash, detection_version, processing_key);

-- ============================================================================
-- 3. scan_runs: Execution history for each pipeline batch run
-- ============================================================================
CREATE TABLE IF NOT EXISTS scan_runs (
    scan_run_id TEXT PRIMARY KEY,
    trigger_type TEXT NOT NULL DEFAULT 'manual'
        CHECK (trigger_type IN ('manual', 'scheduled')),
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'running', 'completed', 'partial', 'failed')),
    detection_version TEXT NOT NULL DEFAULT 'rules-v1',
    processing_key TEXT,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMPTZ,
    companies_attempted INTEGER NOT NULL DEFAULT 0,
    companies_succeeded INTEGER NOT NULL DEFAULT 0,
    companies_partial INTEGER NOT NULL DEFAULT 0,
    companies_failed INTEGER NOT NULL DEFAULT 0,
    companies_skipped_resumed INTEGER NOT NULL DEFAULT 0,
    pages_crawled INTEGER NOT NULL DEFAULT 0,
    pages_processed INTEGER NOT NULL DEFAULT 0,
    pages_unchanged INTEGER NOT NULL DEFAULT 0,
    pages_reprocessed INTEGER NOT NULL DEFAULT 0,
    pages_js_skipped INTEGER NOT NULL DEFAULT 0,
    pages_truncated INTEGER NOT NULL DEFAULT 0,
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
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'running', 'completed', 'partial', 'failed', 'skipped')),
    processing_key TEXT,
    pages_crawled INTEGER NOT NULL DEFAULT 0,
    pages_processed INTEGER NOT NULL DEFAULT 0,
    pages_unchanged INTEGER NOT NULL DEFAULT 0,
    pages_reprocessed INTEGER NOT NULL DEFAULT 0,
    pages_js_skipped INTEGER NOT NULL DEFAULT 0,
    pages_truncated INTEGER NOT NULL DEFAULT 0,
    error TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (scan_run_id, company_id)
);

CREATE INDEX IF NOT EXISTS idx_scan_run_companies_status
    ON scan_run_companies (scan_run_id, status);

-- ============================================================================
-- 5. training_signals: Detected training-demand signals with evidence (T03/T05)
-- ============================================================================
CREATE TABLE IF NOT EXISTS training_signals (
    signal_id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL REFERENCES companies (company_id) ON DELETE CASCADE,
    page_id TEXT NOT NULL REFERENCES website_pages (page_id) ON DELETE CASCADE,
    scan_run_id TEXT REFERENCES scan_runs (scan_run_id) ON DELETE SET NULL,
    intent TEXT NOT NULL
        CHECK (intent IN (
            'looking_for_provider', 'internal_training', 'hiring_trainer_expert',
            'workshop_event', 'technology_adoption', 'not_training_demand'
        )),
    demand_status TEXT NOT NULL DEFAULT 'unknown'
        CHECK (demand_status IN (
            'confirmed', 'planned', 'ongoing', 'completed', 'uncertain', 'unknown'
        )),
    business_role TEXT NOT NULL DEFAULT 'unknown'
        CHECK (business_role IN ('buyer', 'provider', 'partner', 'employer', 'unknown')),
    qualification TEXT NOT NULL DEFAULT 'excluded'
        CHECK (qualification IN (
            'direct_demand', 'potential_demand', 'contextual_signal', 'excluded'
        )),
    topics JSONB NOT NULL DEFAULT '[]'::jsonb,
    evidence_text TEXT NOT NULL,
    evidence_hash TEXT NOT NULL,
    evidence_start INTEGER CHECK (evidence_start >= 0),
    evidence_end INTEGER CHECK (evidence_end > evidence_start),
    chunk_indexes JSONB NOT NULL DEFAULT '[]'::jsonb,
    evidence_validated BOOLEAN NOT NULL DEFAULT FALSE,
    classification_source TEXT
        CHECK (classification_source IN ('rules', 'ai', 'hybrid')),
    confidence DOUBLE PRECISION CHECK (confidence >= 0 AND confidence <= 1),
    confidence_method TEXT,
    review_status TEXT NOT NULL DEFAULT 'needs_review'
        CHECK (review_status IN ('ready', 'needs_review', 'excluded')),
    review_reasons JSONB NOT NULL DEFAULT '[]'::jsonb,
    reason TEXT,
    score INTEGER CHECK (score >= 0 AND score <= 100),
    score_band TEXT,
    score_components JSONB NOT NULL DEFAULT '{}'::jsonb,
    detection_version TEXT,
    rule_version TEXT,
    score_explanation JSONB NOT NULL DEFAULT '{}'::jsonb,
    detected_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_training_signals_dedup UNIQUE (company_id, page_id, intent, evidence_hash)
);

CREATE INDEX IF NOT EXISTS idx_training_signals_company_score
    ON training_signals (company_id, score DESC);

CREATE INDEX IF NOT EXISTS idx_training_signals_review_status
    ON training_signals (review_status, detected_at DESC);
