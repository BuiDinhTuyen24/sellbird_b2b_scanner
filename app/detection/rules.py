"""Conservative VI/EN candidate baseline, not an autonomous buying-demand judge.

Only explicit publisher-attributed, single-sentence activities are matched. Unsupported
or ambiguous paragraphs stay reviewable; absence of a match is not a negative.
"""

from __future__ import annotations

import re
import unicodedata

from app.contracts import ProcessedPage
from app.detection.candidates import CandidateSignal, ChunkAssessment, checked_chunk, ground_assessment

RULES_VERSION = "training-demand-rules-v3"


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
        "TOP03": r"\b(power bi|tableau|dax|business intelligence|data visualization|truc quan hoa du lieu)\b",
        "TOP04": r"\b(genai|generative ai|llm|prompt engineering|rag|ai agents?|tri tue nhan tao|artificial intelligence)\b",
        "TOP05": r"\b(power automate|power apps|power platform|workflow automation|process automation|tu dong hoa quy trinh|low-code|no-code)\b",
        "TOP06": r"\b(etl|elt|data engineering|data pipeline|pipeline du lieu|data warehouse|kho du lieu|data lake|spark|cloud data infrastructure)\b",
    }
    topics = [topic for topic, pattern in patterns.items() if _has(pattern, folded)]
    if re.search(r"\bAI\b", text) and "TOP04" not in topics:
        topics.append("TOP04")
    # T04: AI + ML in one programme is not two independent training topics.
    if "TOP04" in topics and "TOP01" in topics and not _has(
        r"\b(data analytics|data science|thong ke|khoa hoc du lieu|phan tich du lieu)\b", folded
    ):
        topics.remove("TOP01")
    # SQL serving an explicit DE curriculum is TOP06. Python remains an
    # independently stated skill; SQL alone never implies Data Engineering.
    if "TOP06" in topics and "TOP02" in topics and not _has(r"\b(python|pandas)\b", folded):
        topics.remove("TOP02")
    # T04's Python-for-analysis example stays TOP02, not an inferred parent tag.
    if "TOP01" in topics and "TOP02" in topics and not _has(
        r"\b(data science|machine learning|thong ke|khoa hoc du lieu)\b", folded
    ):
        topics.remove("TOP01")
    return sorted(topics)


def _phase(text: str) -> str:
    """Only explicit delivery phases, never the act of searching for a provider."""
    completed = _has(r"\b(da hoan thanh|da ket thuc|completed|finished|da to chuc|nam ngoai|last (?:year|month|quarter))\b", text)
    planned = _has(r"\b(du kien|co ke hoach|se|will|plan|plans|planning|next|quy toi|thang toi|nam toi)\b", text)
    ongoing = _has(r"\b(dang (?:dao tao|to chuc|trien khai|dien ra)|currently training|are training|are participating in|is underway|in progress)\b", text)
    phases = [name for name, present in (("completed", completed), ("planned", planned), ("ongoing", ongoing)) if present]
    # Multiple programmes/timelines require event-level context, not a global
    # completed/planned priority that assigns the old programme to the new one.
    return phases[0] if len(phases) == 1 else "uncertain" if phases else "unknown"


def _publisher_explicit(text: str, page: ProcessedPage) -> bool:
    if _has(r"^(chung toi\b|cong ty chung toi\b|we\b|our company\b)", text):
        return True
    # Only an upstream-verified/curated identity, never a company name guessed
    # from page prose, a URL, title, industry or the first word of a legal name.
    name = _fold((page.publisher_name or "").strip())
    if not name:
        return False
    match = re.match(r"^(?:cbnv |can bo nhan vien |nhan vien |employees (?:of|at) )?" + re.escape(name) + r"\b", text)
    if match is None:
        return False
    tail = text[match.end():].lstrip()
    return not _has(r"^(?:['’]s )?(?:partners?|customers?|clients?)\b", tail)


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
        elif not _publisher_explicit(text, page):
            reason = "publisher_role_not_explicit"
        elif _has(r"\b(khong|chua|chang|never|not|no|if|neu)\b|n't\b", text):
            reason = "negated_or_conditional_context"
        elif _has(r"\b(train(?:ing)? (?:an? )?(?:(?:ai|ml|language) )?models?|huan luyen (?:mo hinh|chatbot))\b", text):
            reason = "model_training_not_human_training"
        elif provider_promotion and _has(r"\b(nhan vien|nhan su|employees|staff|our team)\b", text):
            reason = "multiple_activities_require_context_review"
        elif _has(r"\b(doi tac cua|our partners?|according to|said|cho biet|khach hang (?:dang|tim|co nhu cau)|(?:a |our )?customers? (?:seeking|seek|needs?))\b", text):
            # Even first-person sentences can report a different organization's need.
            reason = "third_party_or_audience_context"
        elif (not provider_promotion and _has(r"\b(khach hang|customers?|clients?)\b", text)
              and not _has(r"\b(workshop|seminar|hoi thao)\b", text)):
            reason = "third_party_or_audience_context"
        elif _has(r"[.!?]\s+\S", raw):
            reason = "multiple_sentences_require_context_review"
        elif ";" in raw or (
            _has(r"\b(and|va)\b", text)
            and _has(r"\b(trien khai|ung dung|deploy|implement|buy|sell|ban|mua|hiring|tuyen)\b", text)
        ):
            reason = "multiple_activities_require_context_review"
        elif (not topics and _has(r"\b(erp|crm|chuyen doi so|digital transformation)\b", text)
              and _has(r"\b(trien khai|ung dung|adopt\w*|deploy\w*|implement\w*)\b", text)
              and not _has(r"\b(dao tao|training|train|upskill|khoa hoc)\b", text)):
            labels = ("not_training_demand", "unknown", "unknown", "excluded")
        elif not topics:
            reason = "topic_not_supported_by_baseline"
        else:
            training = _has(r"\b(dao tao|khoa hoc|nang cao ky nang|upskill|training|train|courses?)\b", text)
            staff = _has(r"\b(cbnv|nhan vien|nhan su|doi ngu|employees|staff|our team)\b", text)
            request = _has(r"\b(tim|tim kiem|thue|seeking|seeks|looking for|seek)\b", text)
            external = _has(r"\b(ben ngoai|external|don vi|nha cung cap|doi tac|provider)\b", text)
            historical = _has(r"\b(da (?:tung|tim|thue|hoan thanh|to chuc)|truoc day|nam ngoai|completed|last (?:year|month|quarter)|previously|formerly|used to|was|were|had|stopped|ceased|cancelled|canceled|ngung|huy)\b", text)
            recruitment = _has(r"\b(tuyen|tuyen dung|hiring|recruiting)\b", text)
            event = _has(r"\b(workshop|seminar|hoi thao)\b", text)
            cooperation = _has(r"\b(co-organiz\w*|joint\w*|cung trien khai|cung to chuc|phoi hop|hop tac|collaborat\w*)\b", text)
            phase = _phase(text)
            if provider_promotion:
                labels = ("not_training_demand", "unknown", "provider", "excluded")
            elif _has(r"\b(stopped|ceased|cancelled|canceled|ngung|huy)\b", text):
                reason = "cancelled_or_stopped_activity_requires_review"
            elif recruitment:
                if training or _has(r"\b(trainer|giang vien|instructor)\b", text):
                    reason = "trainer_role_or_qualification_requires_review"
                else:
                    labels = ("not_training_demand", "unknown", "unknown", "excluded")
            elif cooperation:
                # Partnership is not proof that the publisher buys training.
                if event:
                    labels = ("workshop_event", phase, "partner", "potential_demand" if staff else "contextual_signal")
                else:
                    reason = "partner_activity_requires_context_review"
            elif event:
                if _has(r"\b(khach hang|customers?|clients?|cong dong|community)\b", text):
                    reason = "event_audience_requires_context_review"
                elif request and external and staff:
                    labels = ("workshop_event", phase if phase != "unknown" else "confirmed", "buyer", "direct_demand")
                else:
                    labels = ("workshop_event", phase, "buyer" if staff else "unknown",
                              "potential_demand" if staff else "contextual_signal")
            elif request and training and staff and external:
                if phase == "uncertain" or (historical and phase == "unknown") or (phase == "unknown" and _has(r"\b20\d{2}\b", text)):
                    reason = "demand_status_requires_context_review"
                else:
                    labels = ("looking_for_provider", phase if phase != "unknown" else "confirmed", "buyer", "direct_demand")
            elif training and staff and not external and not request:
                if phase == "uncertain":
                    reason = "conflicting_time_context"
                elif phase == "completed":
                    labels = ("internal_training", "completed", "buyer", "potential_demand")
                elif phase == "planned":
                    labels = ("internal_training", "planned", "buyer", "potential_demand")
                else:
                    labels = ("internal_training", phase, "buyer", "potential_demand")
            elif not training and not event and _has(r"\b(trien khai|ung dung|ap dung|adopt\w*|deploy\w*|implement\w*)\b", text):
                labels = ("technology_adoption", "uncertain", "unknown", "contextual_signal")
            else:
                reason = "no_deterministic_rule"
        if labels is not None:
            signals.append(CandidateSignal(
                intent=labels[0], demand_status=labels[1], business_role=labels[2],
                qualification=labels[3], topics=topics, evidence_text=raw,
                evidence_start=match.start(), evidence_end=match.start() + len(raw),
                reason=f"{RULES_VERSION}: explicit publisher-attributed activity; {labels[0]}.",
            ))
        else:
            reviews.append(f"{reason}:chars={match.start()}-{match.start() + len(raw)}")
    if not signals and not reviews:
        reviews.append("empty_or_unsupported_chunk")
    return ground_assessment(ChunkAssessment(signals=signals, review_reasons=reviews), page, chunk_index)
