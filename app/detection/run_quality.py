"""Technical/coverage diagnostics for emitted pages, not a gold-based quality score."""

from collections import Counter
from urllib.parse import urlsplit

from app.contracts import ProcessedPage, RunSummary
from app.detection.validation import validate_detection_output
from app.scoring.engine import validate_page_scores


def summarize_run_quality(
    summary: RunSummary, pages: list[ProcessedPage], *,
    detection_expected: bool = True, scoring_expected: bool = True,
) -> dict:
    counts = Counter(emitted_pages=len(pages), detection_valid_pages=0, detection_invalid_pages=0,
        detection_missing_pages=0, classified_pages=0, partial_pages=0, failed_pages=0,
        review_only_pages=0, reviewed_chunks=0, signals=0, evidence_valid=0,
        signals_needs_review=0, scored_signals=0, scores_needs_review=0,
        scoring_invalid_pages=0, scoring_missing_pages=0, business_accepted_signals=0)
    counts.update(publisher_identity_missing_pages=0, score_error_signals=0)
    reasons, qualifications, score_reasons = Counter(), Counter(), Counter()
    for page in pages:
        domain = (urlsplit(page.canonical_url).hostname or "").removeprefix("www.")
        counts["publisher_identity_missing_pages"] += (
            not page.publisher_name or page.publisher_name.casefold().removeprefix("www.") == domain)
        if page.detection_output is None:
            counts["detection_missing_pages"] += detection_expected
            continue
        try:
            detected = validate_detection_output(page.detection_output,page,
                                                  expected_detection_version=page.detection_version)
            if detected.processing_status != page.processing_status:
                raise ValueError("Detection and page statuses disagree")
        except ValueError:
            counts["detection_invalid_pages"] += 1
            continue
        counts["detection_valid_pages"] += 1
        counts[{"classified":"classified_pages","partial_truncated":"partial_pages",
                "failed":"failed_pages"}.get(detected.processing_status,"other_pages")] += 1
        reviews = getattr(detected,"chunk_reviews",[])
        counts["reviewed_chunks"] += len(reviews)
        counts["review_only_pages"] += bool(reviews) and not detected.signals
        for chunk in reviews:
            reasons.update(reason.split(":",1)[0] for reason in chunk.review_reasons)
        counts["signals"] += len(detected.signals)
        counts["evidence_valid"] += len(detected.signals)  # full source/offset validator passed above
        qualifications.update(signal.qualification for signal in detected.signals)
        counts["signals_needs_review"] += sum(signal.review_status == "needs_review" for signal in detected.signals)
        if page.scoring_output is None:
            counts["scoring_missing_pages"] += scoring_expected and detected.processing_status == "classified"
            continue
        try:
            scored = validate_page_scores(page.scoring_output,page)
        except ValueError:
            counts["scoring_invalid_pages"] += 1
            continue
        for signal, score in zip(detected.signals,scored["signals"]):
            counts["scored_signals"] += score["total_score"] is not None
            counts["scores_needs_review"] += score["scoring_status"] == "needs_review"
            counts["score_error_signals"] += score["scoring_status"] == "invalid"
            score_reasons.update(score["review_reasons"])
            counts["business_accepted_signals"] += (
                signal.qualification in ("direct_demand","potential_demand")
                and signal.review_status == "ready" and score["scoring_status"] == "scored")
    return {"scope":"emitted_pages_only; cached pages are not re-counted",
        "detection_enabled":detection_expected,"scoring_enabled":scoring_expected,
        "pages_unchanged":summary.pages_unchanged,
        "companies_skipped_resumed":summary.companies_skipped_resumed,
        "counts":dict(counts), "signals_by_qualification":dict(qualifications),
        "chunk_review_reasons":dict(reasons),
        "score_review_reasons":dict(score_reasons),
        "evidence_validity":counts["evidence_valid"]/counts["signals"] if counts["signals"] and not counts["detection_invalid_pages"] else None,
        "evidence_validity_scope":"validated emitted signals only; does not measure rejected candidates or gold label accuracy",
        "precision":None,"recall":None,
        "assessment":"technical_run_only; precision/recall and acceptance require independent PIC-reviewed gold labels"}
