"""T05 'Quy tắc điểm chốt', dated 17/12/2026; provisional QA bands.

Rubric assessments are explicit inputs. The default Rules adapter makes its
conservative rubric choices visible and keeps every heuristic score in review.
Website ownership is never used as evidence of Vietnamese company scope.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timedelta, timezone
from typing import Callable

from app.contracts import ProcessedPage, utc_now
from app.detection.rules import _topics
from app.detection.schema import TrainingSignal
from app.detection.validation import validate_detection_output
from app.scoring.schema import PageScores, Scope, ScoreAssessment, ScoreComponents, SignalScore

SCORING_VERSION = "t05-approved-20261217-v1"
LOCAL_TZ = timezone(timedelta(hours=7), name="Asia/Ho_Chi_Minh")


def fingerprint(value: dict) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(",", ":")).encode()).hexdigest()


def _freshness(published_at: str | None, scored_at: datetime) -> int:
    if scored_at.tzinfo is None:
        raise ValueError("scored_at must be timezone-aware")
    if published_at is None:
        return 0
    if len(published_at) == 10:
        published = date.fromisoformat(published_at)
    else:
        parsed = datetime.fromisoformat(published_at.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            raise ValueError("Ambiguous publication timestamp")
        published = parsed.astimezone(LOCAL_TZ).date()
    age = (scored_at.astimezone(LOCAL_TZ).date() - published).days
    if age < 0:
        raise ValueError("Future publication date")
    for upper, points in ((7, 15), (14, 12), (30, 9), (45, 6), (60, 3)):
        if age <= upper:
            return points
    return 0


def score_signal(signal: TrainingSignal, assessment: ScoreAssessment, *,
                 signal_index: int, published_at: str | None, scored_at: datetime) -> SignalScore:
    """Pure scoring: no label mutation, no hidden confidence or keyword-count bonus."""
    if scored_at.tzinfo is None:
        raise ValueError("scored_at must be timezone-aware")
    base = dict(signal_index=signal_index, signal_hash=fingerprint(signal.model_dump(mode="json")),
                assessment=assessment, components=None, subtotal=None, total_score=None, score_band=None,
                exclusion_reason=None, review_reasons=[], score_explanation=assessment.reason)
    if signal.qualification == "excluded" or assessment.company_scope == "excluded":
        return SignalScore(**{**base, "scoring_status": "excluded",
                             "exclusion_reason": "qualification_excluded" if signal.qualification == "excluded" else "company_out_of_scope"})
    if assessment.evidence_quality == "invalid":
        return SignalScore(**{**base, "scoring_status": "invalid", "review_reasons": ["invalid_evidence_quality"]})
    try:
        fresh = _freshness(published_at, scored_at)
    except (ValueError, TypeError):
        return SignalScore(**{**base, "scoring_status": "invalid", "review_reasons": ["invalid_publication_date"]})
    components = ScoreComponents(
        intent_score={"looking_for_provider": 35, "internal_training": 28,
                      "hiring_trainer_expert": 22, "workshop_event": 18,
                      "technology_adoption": 10, "not_training_demand": 0}[signal.intent],
        topic_fit_score={"strong": 20, "partial": 12, "weak": 5, "none": 0}[assessment.topic_fit],
        evidence_quality_score={"strong": 20, "good": 14, "weak": 7}[assessment.evidence_quality],
        freshness_score=fresh,
        company_fit_score={"verified": 10, "partially_verified": 5, "unverified": 0}[assessment.company_scope],
    )
    subtotal = sum(components.model_dump().values())
    total = min(subtotal, 39) if signal.qualification == "contextual_signal" else subtotal
    reviews = list(signal.review_reasons)
    if published_at is None:
        reviews.append("publication_date_unavailable")
    if signal.review_status != "ready":
        reviews.append("detection_not_ready")
    if assessment.company_scope != "verified":
        reviews.append("company_scope_" + assessment.company_scope)
    if not signal.topics:
        reviews.append("topic_not_established")
    if signal.business_role == "unknown":
        reviews.append("business_role_unknown")
    return SignalScore(**{**base, "components": components, "subtotal": subtotal, "total_score": total,
        "score_band": "high" if total >= 80 else "medium" if total >= 60 else "low" if total >= 40 else "very_low",
        "scoring_status": "needs_review" if reviews else "scored", "review_reasons": list(dict.fromkeys(reviews)),
        "score_explanation": f"{assessment.reason} Components={components.model_dump()}; subtotal={subtotal}; "
                             f"contextual_cap={'39' if signal.qualification == 'contextual_signal' else 'none'}; total={total}."})


class Scorer:
    """Pipeline callback returning a sidecar; injectable, versioned rubric for QA."""

    scoring_version = SCORING_VERSION

    def __init__(self, *, company_scopes: dict[str, Scope] | None = None,
                 assess: Callable[[ProcessedPage, TrainingSignal], ScoreAssessment] | None = None,
                 assessment_version: str | None = None):
        self.company_scopes = dict(company_scopes or {})
        if assess is not None and not assessment_version:
            raise ValueError("Custom rubric requires assessment_version")
        self.assess = assess
        self.processing_version = SCORING_VERSION + "." + fingerprint({
            "company_scopes": self.company_scopes, "rubric": assessment_version or "rules-rubric-v1"})

    def __call__(self, page: ProcessedPage) -> dict | None:
        if page.detection_output is None or page.detection_version is None:
            raise ValueError("Scoring requires validated Detection output")
        detected = validate_detection_output(page.detection_output, page,
                                             expected_detection_version=page.detection_version)
        if detected.processing_status != "classified":
            return None
        stamp = utc_now()
        scores = []
        for index, signal in enumerate(detected.signals):
            if self.assess is not None:
                assessment = self.assess(page.model_copy(deep=True), signal.model_copy(deep=True))
            else:
                supported = bool(signal.topics) and set(signal.topics).issubset(_topics(signal.evidence_text))
                context = signal.qualification == "contextual_signal"
                # This rubric is a visible machine assessment, not a gold label.
                assessment = ScoreAssessment(
                    topic_fit="weak" if context and supported else "strong" if supported else "none",
                    evidence_quality="weak" if context or page.low_context else "strong" if signal.business_role == "buyer" else "good",
                    company_scope=self.company_scopes.get(page.company_id, "unverified"),
                    reason="Rules QA rubric: literal grounded evidence, explicit topic indicators; company scope supplied independently.")
            score = score_signal(signal, assessment, signal_index=index,
                                 published_at=page.published_at, scored_at=stamp)
            if score.scoring_status not in ("excluded", "invalid"):
                score.scoring_status = "needs_review"
                score.review_reasons = list(dict.fromkeys(score.review_reasons + ["rubric_requires_pic_review"]))
            scores.append(score)
        return PageScores(scoring_version=self.processing_version, company_id=page.company_id,
                          page_id=page.page_id, content_hash=page.content_hash,
                          detection_version=page.detection_version, detection_hash=fingerprint(page.detection_output),
                          processing_key=page.processing_key, scored_at=stamp.isoformat(), signals=scores).model_dump(mode="json")


def validate_page_scores(payload: dict, page: ProcessedPage) -> dict:
    """Bind callback output to the exact page and independently recheck arithmetic."""
    result = PageScores.model_validate(payload)
    if page.detection_output is None:
        raise ValueError("Scores require Detection")
    detected = validate_detection_output(page.detection_output, page, expected_detection_version=page.detection_version)
    if (detected.processing_status != "classified" or result.company_id != page.company_id
            or result.page_id != page.page_id or result.content_hash != page.content_hash
            or result.detection_version != page.detection_version or result.processing_key != page.processing_key
            or result.detection_hash != fingerprint(page.detection_output)):
        raise ValueError("Scoring source mismatch")
    stamp = datetime.fromisoformat(result.scored_at)
    if stamp.tzinfo is None or [s.signal_index for s in result.signals] != list(range(len(detected.signals))):
        raise ValueError("Scoring timestamp or coverage invalid")
    for signal, scored in zip(detected.signals, result.signals):
        expected = score_signal(signal, scored.assessment, signal_index=scored.signal_index,
                                published_at=page.published_at, scored_at=stamp)
        if any(getattr(scored, field) != getattr(expected, field) for field in (
            "signal_hash", "components", "subtotal", "total_score", "score_band", "exclusion_reason")):
            raise ValueError("Scoring arithmetic/source mismatch")
        if expected.scoring_status != "scored" and scored.scoring_status != expected.scoring_status:
            raise ValueError("Scoring must not remove a required review/error")
        if not set(expected.review_reasons).issubset(scored.review_reasons):
            raise ValueError("Scoring must preserve review reasons")
    return result.model_dump(mode="json")


score_processed_page = Scorer()


def scoring_fields(page: ProcessedPage, signal_index: int) -> dict:
    """Projection for the PR #3 training_signals columns, without editing Detection.

    The Supabase adapter must merge these fields into its signal payload and store
    the sidecar with the page/checkpoint. It must not extend detection_output-v2.
    """
    if page.scoring_output is None:
        raise ValueError("Scoring output missing")
    payload = validate_page_scores(page.scoring_output, page)
    score = payload["signals"][signal_index]
    return {"score": score["total_score"], "score_band": score["score_band"],
            "score_components": score["components"] or {},
            "score_explanation": {"scoring_version": payload["scoring_version"],
                "scored_at": payload["scored_at"], "detection_hash": payload["detection_hash"],
                "signal_hash": score["signal_hash"], "scoring_status": score["scoring_status"],
                "assessment": score["assessment"], "subtotal": score["subtotal"],
                "review_reasons": score["review_reasons"], "exclusion_reason": score["exclusion_reason"],
                "explanation": score["score_explanation"]}}
