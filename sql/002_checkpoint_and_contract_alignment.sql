-- Sellbird Radar MVP - Idempotent Upgrade Migration 002
-- Task: D04/D05 (Owner: Dung)
-- Safely upgrades an existing Supabase DB created from an earlier 001_initial_schema.sql
-- to align 100% with app/contracts.py, app/detection/schema.py, and app/pipeline/orchestrator.py.
-- Safe to run repeatedly (idempotent).

-- ============================================================================
-- 1. website_pages: add chunk_layout_hash, processing_key & detection columns
-- ============================================================================
ALTER TABLE website_pages
    ADD COLUMN IF NOT EXISTS chunk_layout_hash TEXT,
    ADD COLUMN IF NOT EXISTS processing_key TEXT,
    ADD COLUMN IF NOT EXISTS truncated BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS unprocessed_char_count INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS processing_status TEXT NOT NULL DEFAULT 'pending',
    ADD COLUMN IF NOT EXISTS detection_version TEXT,
    ADD COLUMN IF NOT EXISTS detection_output JSONB;

DROP INDEX IF EXISTS idx_website_pages_checkpoint;
CREATE INDEX IF NOT EXISTS idx_website_pages_checkpoint
    ON website_pages (company_id, content_hash, detection_version, processing_key);

-- ============================================================================
-- 2. scan_runs: add processing_key, companies_partial & pipeline counters
-- ============================================================================
ALTER TABLE scan_runs
    ADD COLUMN IF NOT EXISTS detection_version TEXT NOT NULL DEFAULT 'rules-v1',
    ADD COLUMN IF NOT EXISTS processing_key TEXT,
    ADD COLUMN IF NOT EXISTS companies_partial INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS companies_skipped_resumed INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS pages_reprocessed INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS pages_truncated INTEGER NOT NULL DEFAULT 0;

-- ============================================================================
-- 3. scan_run_companies: ensure pending default, running status, processing_key
-- ============================================================================
ALTER TABLE scan_run_companies
    ADD COLUMN IF NOT EXISTS processing_key TEXT,
    ADD COLUMN IF NOT EXISTS pages_reprocessed INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS pages_truncated INTEGER NOT NULL DEFAULT 0;

ALTER TABLE scan_run_companies
    ALTER COLUMN status SET DEFAULT 'pending';

DO $$
DECLARE
    constraint_name TEXT;
BEGIN
    SELECT con.conname INTO constraint_name
    FROM pg_constraint con
    JOIN pg_class rel ON rel.oid = con.conrelid
    WHERE rel.relname = 'scan_run_companies'
      AND con.contype = 'c'
      AND pg_get_constraintdef(con.oid) LIKE '%status%';

    IF constraint_name IS NOT NULL THEN
        EXECUTE format('ALTER TABLE scan_run_companies DROP CONSTRAINT %I', constraint_name);
    END IF;

    ALTER TABLE scan_run_companies
        ADD CONSTRAINT chk_scan_run_companies_status
        CHECK (status IN ('pending', 'running', 'completed', 'partial', 'failed', 'skipped'));
END $$;

-- ============================================================================
-- 4. training_signals: rename evidence_quote -> evidence_text & align T03/T05
-- ============================================================================
DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = 'training_signals'
          AND column_name = 'evidence_quote'
    ) AND NOT EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = 'training_signals'
          AND column_name = 'evidence_text'
    ) THEN
        ALTER TABLE training_signals RENAME COLUMN evidence_quote TO evidence_text;
    END IF;
END $$;

ALTER TABLE training_signals
    ADD COLUMN IF NOT EXISTS demand_status TEXT NOT NULL DEFAULT 'unknown',
    ADD COLUMN IF NOT EXISTS business_role TEXT NOT NULL DEFAULT 'unknown',
    ADD COLUMN IF NOT EXISTS qualification TEXT NOT NULL DEFAULT 'excluded',
    ADD COLUMN IF NOT EXISTS evidence_start INTEGER,
    ADD COLUMN IF NOT EXISTS evidence_end INTEGER,
    ADD COLUMN IF NOT EXISTS chunk_indexes JSONB NOT NULL DEFAULT '[]'::jsonb,
    ADD COLUMN IF NOT EXISTS evidence_validated BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS classification_source TEXT,
    ADD COLUMN IF NOT EXISTS confidence_method TEXT,
    ADD COLUMN IF NOT EXISTS review_status TEXT NOT NULL DEFAULT 'needs_review',
    ADD COLUMN IF NOT EXISTS review_reasons JSONB NOT NULL DEFAULT '[]'::jsonb,
    ADD COLUMN IF NOT EXISTS reason TEXT,
    ADD COLUMN IF NOT EXISTS score_band TEXT,
    ADD COLUMN IF NOT EXISTS score_components JSONB NOT NULL DEFAULT '{}'::jsonb,
    ADD COLUMN IF NOT EXISTS detection_version TEXT;

CREATE INDEX IF NOT EXISTS idx_training_signals_review_status
    ON training_signals (review_status, detected_at DESC);
