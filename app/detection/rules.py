"""Conservative VI/EN candidate baseline, not an autonomous buying-demand judge.

Only explicit first-person, single-sentence activities are matched. Unsupported
or ambiguous paragraphs stay reviewable; absence of a match is not a negative.
"""

from __future__ import annotations

import re
import unicodedata

from app.contracts import ProcessedPage
from app.detection.candidates import CandidateSignal, ChunkAssessment, checked_chunk, ground_assessment

RULES_VERSION = "training-demand-rules-v1"


def _fold(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text.lower())
                   if not unicodedata.combining(c)).replace("đ", "d")


def _has(pattern: str, text: str) -> bool:
    return re.search(pattern, text) is not None


def _topics(text: str) -> list[str]:
    folded = _fold(text)
    patterns = {
        "TOP01": r"\b(data analytics|data science|machine learning|thong ke|khoa hoc du lieu|phan tich du lieu)\b",
        "TOP02": r"\b(sql|python|pandas)\b",
        "TOP03": r"\b(power bi|tableau|dax|business intelligence|truc quan hoa du lieu)\b",
        "TOP04": r"\b(genai|generative ai|llm|tri tue nhan tao|artificial intelligence)\b",
        "TOP05": r"\b(power automate|power apps|power platform)\b",
        "TOP06": r"\b(etl|elt|data engineering|data pipeline|pipeline du lieu|data warehouse|kho du lieu|data lake)\b",
    }
    topics = [topic for topic, pattern in patterns.items() if _has(pattern, folded)]
    if re.search(r"\bAI\b", text) and "TOP04" not in topics:
        topics.append("TOP04")
    # T04's Python-for-analysis example stays TOP02, not an inferred parent tag.
    if "TOP01" in topics and "TOP02" in topics and not _has(
        r"\b(data science|machine learning|thong ke|khoa hoc du lieu)\b", folded
    ):
        topics.remove("TOP01")
    return sorted(topics)


def assess_rules(page: ProcessedPage, chunk_index: int) -> ChunkAssessment:
    """Return internal candidates/review reasons with exact local chunk offsets.

    This is deliberately not PipelineOrchestrator's final page-level callback.
    H07 must aggregate assessments, preserve reviews and validate the page output.
    """
    chunk = checked_chunk(page, chunk_index)
    signals: list[CandidateSignal] = []
    reviews: list[str] = []
    if page.low_context:
        reviews.append("low_context")
    if page.truncated:
        reviews.append("page_truncated")
    for match in re.finditer(r"\S[\s\S]*?(?=\n[ \t]*\n|\Z)", chunk.text):
        raw = match.group().rstrip()
        text = _fold(raw)
        reason: str | None = None
        labels: tuple[str, str, str, str] | None = None
        topics = _topics(raw)
        provider_promotion = (
            _has(r"\b(ban|tuyen sinh|mo lop|sell|selling|offer|offering)\b", text)
            and _has(r"\b(khoa hoc|courses?)\b", text)
            and _has(r"\b(khach hang|hoc vien|clients?|customers?|tuyen sinh)\b", text)
        )
        if _has(r"\b(ignore|disregard|system prompt|bo qua chi dan|bo qua huong dan)\b", text):
            reason = "instruction_like_source"
        elif not _has(r"^(chung toi\b|cong ty chung toi\b|we\b|our company\b)", text):
            reason = "publisher_role_not_explicit"
        elif _has(r"\b(khong|chua|chang|never|not|no|if|neu)\b|n't\b", text):
            reason = "negated_or_conditional_context"
        elif provider_promotion and _has(r"\b(nhan vien|nhan su|employees|staff|our team)\b", text):
            reason = "multiple_activities_require_context_review"
        elif _has(r"\b(khach hang|doi tac cua|customers?|clients?|according to|said|cho biet)\b", text) and not provider_promotion:
            # Even first-person sentences can report a different organization's need.
            reason = "third_party_or_audience_context"
        elif _has(r"[.!?]\s+\S", raw):
            reason = "multiple_sentences_require_context_review"
        elif ";" in raw or (
            _has(r"\b(and|va)\b", text)
            and _has(r"\b(trien khai|ung dung|deploy|implement|buy|sell|ban|mua|hiring|tuyen)\b", text)
        ):
            reason = "multiple_activities_require_context_review"
        elif _has(r"\b(workshop|seminar|hoi thao|co-organiz|joint|cung trien khai|cung to chuc)\b", text):
            reason = "event_or_partner_policy_unresolved"
        elif ("TOP01" in topics and "TOP04" in topics) or ("TOP02" in topics and "TOP06" in topics):
            reason = "topic_overlap_policy_unresolved"
        elif not topics:
            reason = "topic_not_supported_by_baseline"
        else:
            training = _has(r"\b(dao tao|khoa hoc|nang cao ky nang|upskill|training|train|courses?)\b", text)
            staff = _has(r"\b(nhan vien|nhan su|doi ngu|employees|staff|our team)\b", text)
            request = _has(r"\b(tim|tim kiem|thue|seeking|seeks|looking for|seek)\b", text)
            external = _has(r"\b(ben ngoai|external|don vi|nha cung cap|doi tac|provider)\b", text)
            planned = _has(r"\b(du kien|co ke hoach|se|will|plan|plans|planning|next|quy toi|thang toi|nam toi)\b", text)
            historical = _has(r"\b(da (?:tung|tim|thue|hoan thanh|to chuc)|truoc day|nam ngoai|completed|last (?:year|month|quarter)|previously|formerly|used to|was|were|had|stopped|ceased|cancelled|canceled|ngung|huy)\b", text)
            recruitment = _has(r"\b(tuyen|tuyen dung|hiring|recruiting)\b", text)
            if provider_promotion:
                labels = ("not_training_demand", "unknown", "provider", "excluded")
            elif recruitment:
                if training or _has(r"\b(trainer|giang vien|instructor)\b", text):
                    reason = "trainer_role_or_qualification_requires_review"
                else:
                    labels = ("not_training_demand", "unknown", "unknown", "excluded")
            elif request and training and staff and external:
                if planned or historical or _has(r"\b20\d{2}\b", text):
                    reason = "demand_status_policy_unresolved"
                else:
                    labels = ("looking_for_provider", "confirmed", "buyer", "direct_demand")
            elif training and staff and not external and not request:
                if historical and planned:
                    reason = "conflicting_time_context"
                elif historical:
                    labels = ("internal_training", "completed", "buyer", "potential_demand")
                elif planned:
                    labels = ("internal_training", "planned", "buyer", "potential_demand")
                else:
                    reason = "training_phase_requires_review"
            else:
                reason = "no_deterministic_rule"
        if labels is not None:
            signals.append(CandidateSignal(
                intent=labels[0], demand_status=labels[1], business_role=labels[2],
                qualification=labels[3], topics=topics, evidence_text=raw,
                evidence_start=match.start(), evidence_end=match.start() + len(raw),
                reason=f"{RULES_VERSION}: explicit first-person activity; {labels[0]}.",
            ))
        else:
            reviews.append(f"{reason}:chars={match.start()}-{match.start() + len(raw)}")
    if not signals and not reviews:
        reviews.append("empty_or_unsupported_chunk")
    return ground_assessment(ChunkAssessment(signals=signals, review_reasons=reviews), page, chunk_index)
