-- Scoring integration: apply after 001 and 002, following team review.
-- Additive/rerunnable; historical rows remain available in training_signals.
BEGIN;

ALTER TABLE public.website_pages ADD COLUMN IF NOT EXISTS scoring_output JSONB;
ALTER TABLE public.training_signals
    ADD COLUMN IF NOT EXISTS content_hash TEXT,
    ADD COLUMN IF NOT EXISTS processing_key TEXT;

-- Earlier 001 versions used TEXT confidence. Convert only lossless numeric
-- values; stop the whole migration if legacy labels need a human decision.
DO $upgrade$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns
               WHERE table_schema = 'public' AND table_name = 'training_signals'
                 AND column_name = 'confidence' AND data_type IN ('text', 'character varying')) THEN
        IF EXISTS (SELECT 1 FROM public.training_signals WHERE confidence IS NOT NULL AND
            CASE WHEN btrim(confidence) ~ '^[-+]?[0-9]+([.][0-9]+)?([eE][-+]?[0-9]+)?$'
                 THEN btrim(confidence)::NUMERIC NOT BETWEEN 0 AND 1 ELSE TRUE END) THEN
            RAISE EXCEPTION 'Legacy confidence requires manual review; no values were changed';
        END IF;
        ALTER TABLE public.training_signals ALTER COLUMN confidence TYPE DOUBLE PRECISION
            USING confidence::DOUBLE PRECISION;
    END IF;
END;
$upgrade$;

-- One PostgREST transaction: failed signal writes also roll back the page.
-- SECURITY INVOKER preserves the caller's existing table/RLS rights.
CREATE OR REPLACE FUNCTION public.persist_detection_checkpoint(p_page JSONB, p_signals JSONB)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
    v_page public.website_pages;
    v_signal public.training_signals;
    v_item JSONB;
    v_saved_page_id TEXT;
    v_count INTEGER := 0;
BEGIN
    IF jsonb_typeof(p_page) IS DISTINCT FROM 'object'
       OR jsonb_typeof(p_signals) IS DISTINCT FROM 'array' THEN
        RAISE EXCEPTION 'Invalid checkpoint payload';
    END IF;
    SELECT * INTO v_page FROM jsonb_populate_record(NULL::public.website_pages, p_page);
    INSERT INTO public.website_pages AS current_page (
        page_id, company_id, url, canonical_url, page_title, clean_text, section_heading,
        content_hash, chunk_layout_hash, page_type, language, published_at, fetched_at,
        crawl_status, low_context, truncated, unprocessed_char_count, processing_status,
        detection_version, processing_key, detection_output, scoring_output,
        discovered_attachments, updated_at
    ) VALUES (
        v_page.page_id, v_page.company_id, v_page.url, v_page.canonical_url,
        v_page.page_title, v_page.clean_text, v_page.section_heading,
        v_page.content_hash, v_page.chunk_layout_hash, v_page.page_type, v_page.language,
        v_page.published_at, v_page.fetched_at, v_page.crawl_status,
        v_page.low_context, v_page.truncated, v_page.unprocessed_char_count,
        v_page.processing_status, v_page.detection_version, v_page.processing_key,
        v_page.detection_output, v_page.scoring_output, v_page.discovered_attachments, v_page.updated_at
    ) ON CONFLICT (company_id, canonical_url) DO UPDATE SET
        url = EXCLUDED.url, page_title = EXCLUDED.page_title, clean_text = EXCLUDED.clean_text,
        section_heading = EXCLUDED.section_heading, content_hash = EXCLUDED.content_hash,
        chunk_layout_hash = EXCLUDED.chunk_layout_hash, page_type = EXCLUDED.page_type,
        language = EXCLUDED.language, published_at = EXCLUDED.published_at,
        fetched_at = EXCLUDED.fetched_at, crawl_status = EXCLUDED.crawl_status,
        low_context = EXCLUDED.low_context, truncated = EXCLUDED.truncated,
        unprocessed_char_count = EXCLUDED.unprocessed_char_count,
        processing_status = EXCLUDED.processing_status, detection_version = EXCLUDED.detection_version,
        processing_key = EXCLUDED.processing_key, detection_output = EXCLUDED.detection_output,
        scoring_output = EXCLUDED.scoring_output,
        discovered_attachments = EXCLUDED.discovered_attachments, updated_at = EXCLUDED.updated_at
    WHERE current_page.page_id = EXCLUDED.page_id
    RETURNING page_id INTO v_saved_page_id;
    IF v_saved_page_id IS NULL THEN
        RAISE EXCEPTION 'Existing page identity requires migration review';
    END IF;

    FOR v_item IN SELECT value FROM jsonb_array_elements(p_signals) LOOP
        SELECT * INTO v_signal FROM jsonb_populate_record(NULL::public.training_signals, v_item);
        IF v_signal.page_id IS DISTINCT FROM v_saved_page_id
           OR v_signal.company_id IS DISTINCT FROM v_page.company_id
           OR v_signal.content_hash IS DISTINCT FROM v_page.content_hash
           OR v_signal.processing_key IS DISTINCT FROM v_page.processing_key
           OR v_signal.detection_version IS DISTINCT FROM v_page.detection_version THEN
            RAISE EXCEPTION 'Signal source does not match checkpoint';
        END IF;
        INSERT INTO public.training_signals (
            signal_id, company_id, page_id, scan_run_id, intent, demand_status, business_role,
            qualification, topics, evidence_text, evidence_hash, evidence_start, evidence_end,
            chunk_indexes, evidence_validated, classification_source, confidence, confidence_method,
            review_status, review_reasons, reason, score, score_band, score_components,
            detection_version, content_hash, processing_key, rule_version, score_explanation
        ) VALUES (
            v_signal.signal_id, v_signal.company_id, v_signal.page_id, v_signal.scan_run_id,
            v_signal.intent, v_signal.demand_status, v_signal.business_role, v_signal.qualification,
            v_signal.topics, v_signal.evidence_text, v_signal.evidence_hash,
            v_signal.evidence_start, v_signal.evidence_end, v_signal.chunk_indexes,
            v_signal.evidence_validated, v_signal.classification_source, v_signal.confidence,
            v_signal.confidence_method, v_signal.review_status, v_signal.review_reasons,
            v_signal.reason, v_signal.score, v_signal.score_band, v_signal.score_components,
            v_signal.detection_version, v_signal.content_hash, v_signal.processing_key,
            v_signal.rule_version, v_signal.score_explanation
        ) ON CONFLICT (company_id, page_id, intent, evidence_hash) DO UPDATE SET
            scan_run_id = EXCLUDED.scan_run_id, demand_status = EXCLUDED.demand_status,
            business_role = EXCLUDED.business_role, qualification = EXCLUDED.qualification,
            topics = EXCLUDED.topics, evidence_text = EXCLUDED.evidence_text,
            evidence_start = EXCLUDED.evidence_start, evidence_end = EXCLUDED.evidence_end,
            chunk_indexes = EXCLUDED.chunk_indexes, evidence_validated = EXCLUDED.evidence_validated,
            classification_source = EXCLUDED.classification_source, confidence = EXCLUDED.confidence,
            confidence_method = EXCLUDED.confidence_method, review_status = EXCLUDED.review_status,
            review_reasons = EXCLUDED.review_reasons, reason = EXCLUDED.reason, score = EXCLUDED.score,
            score_band = EXCLUDED.score_band, score_components = EXCLUDED.score_components,
            detection_version = EXCLUDED.detection_version, content_hash = EXCLUDED.content_hash,
            processing_key = EXCLUDED.processing_key, rule_version = EXCLUDED.rule_version,
            score_explanation = EXCLUDED.score_explanation;
        v_count := v_count + 1;
    END LOOP;
    RETURN jsonb_build_object('page_id', v_saved_page_id, 'signals_written', v_count);
END;
$function$;

REVOKE ALL ON FUNCTION public.persist_detection_checkpoint(JSONB, JSONB) FROM PUBLIC;
REVOKE ALL ON FUNCTION public.persist_detection_checkpoint(JSONB, JSONB) FROM anon, authenticated;
GRANT EXECUTE ON FUNCTION public.persist_detection_checkpoint(JSONB, JSONB) TO service_role;

-- Old rows remain readable explicitly as history, but default queries show only
-- literal signals belonging to the completed current snapshot.
CREATE OR REPLACE VIEW public.current_training_signals
WITH (security_invoker = true) AS
SELECT s.* FROM public.training_signals s
JOIN public.website_pages p ON p.page_id = s.page_id AND p.company_id = s.company_id
WHERE p.processing_status = 'classified'
  AND s.content_hash = p.content_hash
  AND s.detection_version = p.detection_version
  AND s.processing_key IS NOT DISTINCT FROM p.processing_key
  AND EXISTS (
      SELECT 1 FROM jsonb_array_elements(
          CASE WHEN jsonb_typeof(p.detection_output -> 'signals') = 'array'
               THEN p.detection_output -> 'signals' ELSE '[]'::JSONB END) signal
      WHERE signal ->> 'intent' = s.intent
        AND signal ->> 'evidence_text' = s.evidence_text
        AND signal -> 'evidence_start' = to_jsonb(s.evidence_start)
        AND signal -> 'evidence_end' = to_jsonb(s.evidence_end)
  );

REVOKE ALL ON public.current_training_signals FROM PUBLIC;
REVOKE ALL ON public.current_training_signals FROM anon, authenticated;
GRANT SELECT ON public.current_training_signals TO service_role;

COMMIT;
