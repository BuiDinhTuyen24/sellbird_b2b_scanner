"""Contract and source-grounding tests; synthetic data, no AI/network calls."""

from __future__ import annotations

import copy
import hashlib
import json
import unittest
import unicodedata

from pydantic import ValidationError

from app.contracts import ContentChunk, ProcessedPage
from app.detection import DetectionOutput, DetectionValidationError, validate_detection_output

VERSION = "taxonomy-v1.rules-v1.chunk-v1.confidence-v0"
QUOTE = "Công ty tìm đối tác bên ngoài đào tạo AI cho nhân viên."


def fixture() -> tuple[ProcessedPage, dict]:
    text = f"Thông báo.\n\n{QUOTE}\n\nThông tin chung."
    content_hash = hashlib.sha256(" ".join(text.split()).encode("utf-8")).hexdigest()
    page = ProcessedPage(
        company_id="company-1", page_id="page-1", canonical_url="https://example.com/training",
        clean_text=text, content_hash=content_hash,
        chunks=[ContentChunk(chunk_index=0, text=text, char_start=0, char_end=len(text))],
    )
    start = text.index(QUOTE)
    payload = {
        "schema_version": "detection-output-v1", "detection_version": VERSION,
        "company_id": page.company_id, "page_id": page.page_id,
        "source_url": page.canonical_url, "content_hash": content_hash,
        "processing_status": "classified", "truncated": False, "unprocessed_char_count": 0,
        "chunk_results": [{"chunk_index": 0, "processing_status": "classified", "error_code": None}],
        "signals": [{
            "intent": "looking_for_provider", "demand_status": "confirmed",
            "business_role": "buyer", "qualification": "direct_demand", "topics": ["TOP04"],
            "evidence_text": QUOTE, "evidence_start": start, "evidence_end": start + len(QUOTE),
            "chunk_indexes": [0], "evidence_validated": True,
            "classification_source": "rules", "confidence": None,
            "confidence_method": "not_calibrated", "review_status": "needs_review",
            "review_reasons": ["confidence_not_calibrated"], "reason": "Explicit external training request.",
        }],
        "errors": [],
    }
    return page, payload


class DetectionSchemaTests(unittest.TestCase):
    def test_valid_json_and_schema_export(self) -> None:
        _, payload = fixture()
        parsed = DetectionOutput.model_validate_json(json.dumps(payload, ensure_ascii=False))
        self.assertEqual(parsed.model_dump(), payload)
        schema = DetectionOutput.model_json_schema()
        self.assertFalse(schema["additionalProperties"])
        self.assertIn("demand_status", schema["$defs"]["TrainingSignal"]["required"])

    def test_missing_extra_and_legacy_fields_rejected(self) -> None:
        _, original = fixture()
        for field in ("page_id", "signals", "errors"):
            with self.subTest(missing=field):
                payload = copy.deepcopy(original)
                del payload[field]
                with self.assertRaises(ValidationError):
                    DetectionOutput.model_validate(payload)
        payload = copy.deepcopy(original)
        payload["signals"][0]["status"] = "confirmed"
        with self.assertRaises(ValidationError):
            DetectionOutput.model_validate(payload)
        payload = copy.deepcopy(original)
        payload["extra"] = True
        with self.assertRaises(ValidationError):
            DetectionOutput.model_validate(payload)

    def test_strict_types_enums_ranges_and_nonfinite_values(self) -> None:
        _, original = fixture()
        mutations = [
            ("intent", "unknown"), ("topics", ["unknown"]), ("confidence", "0.9"),
            ("confidence", True), ("confidence", -0.1), ("confidence", 1.1),
            ("confidence", float("nan")), ("confidence", float("inf")),
            ("evidence_start", "12"), ("evidence_start", True),
            ("evidence_end", 0), ("reason", "   "), ("evidence_validated", False),
        ]
        for key, value in mutations:
            with self.subTest(field=key, value=value):
                payload = copy.deepcopy(original)
                payload["signals"][0][key] = value
                with self.assertRaises(ValidationError):
                    DetectionOutput.model_validate(payload)

    def test_duplicate_topics_chunks_and_results_rejected(self) -> None:
        _, original = fixture()
        for field in ("topics", "chunk_indexes"):
            payload = copy.deepcopy(original)
            payload["signals"][0][field] *= 2
            with self.subTest(field=field), self.assertRaises(ValidationError):
                DetectionOutput.model_validate(payload)
        original["chunk_results"] *= 2
        with self.assertRaises(ValidationError):
            DetectionOutput.model_validate(original)

    def test_contradictory_intent_role_qualification_rejected(self) -> None:
        _, original = fixture()
        for field, value in (("qualification", "potential_demand"), ("business_role", "provider")):
            payload = copy.deepcopy(original)
            payload["signals"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValidationError):
                DetectionOutput.model_validate(payload)

    def test_excluded_result_retains_evidence(self) -> None:
        _, payload = fixture()
        payload["signals"][0].update(
            intent="not_training_demand", qualification="excluded",
            business_role="provider", review_status="excluded",
        )
        self.assertEqual(DetectionOutput.model_validate(payload).signals[0].qualification, "excluded")
        payload["signals"][0]["review_status"] = "ready"
        with self.assertRaises(ValidationError):
            DetectionOutput.model_validate(payload)

    def test_empty_success_is_distinct_from_failure(self) -> None:
        _, payload = fixture()
        payload["signals"] = []
        self.assertEqual(DetectionOutput.model_validate(payload).processing_status, "classified")
        payload["processing_status"] = "failed"
        with self.assertRaises(ValidationError):
            DetectionOutput.model_validate(payload)

    def test_failed_chunk_requires_matching_error(self) -> None:
        _, payload = fixture()
        payload.update(processing_status="failed", signals=[])
        payload["chunk_results"][0].update(processing_status="failed", error_code="timeout")
        with self.assertRaises(ValidationError):
            DetectionOutput.model_validate(payload)
        payload["errors"] = [{"chunk_index": 0, "error_code": "timeout", "retryable": True}]
        self.assertEqual(DetectionOutput.model_validate(payload).processing_status, "failed")
        payload["errors"][0]["error_code"] = "refusal"
        with self.assertRaises(ValidationError):
            DetectionOutput.model_validate(payload)

    def test_incomplete_pages_cannot_claim_success(self) -> None:
        _, original = fixture()
        for status in ("pending", "failed", "processed"):
            payload = copy.deepcopy(original)
            payload["chunk_results"][0]["processing_status"] = status
            with self.subTest(status=status), self.assertRaises(ValidationError):
                DetectionOutput.model_validate(payload)

    def test_truncation_is_not_a_full_page_negative(self) -> None:
        _, payload = fixture()
        payload.update(signals=[], truncated=True, unprocessed_char_count=30)
        with self.assertRaises(ValidationError):
            DetectionOutput.model_validate(payload)
        payload["processing_status"] = "partial_truncated"
        self.assertTrue(DetectionOutput.model_validate(payload).truncated)

    def test_uncalibrated_confidence_and_unexplained_review_rejected(self) -> None:
        _, payload = fixture()
        payload["signals"][0]["confidence"] = 0.99
        with self.assertRaises(ValidationError):
            DetectionOutput.model_validate(payload)
        payload["signals"][0]["confidence"] = None
        payload["signals"][0]["review_reasons"] = []
        with self.assertRaises(ValidationError):
            DetectionOutput.model_validate(payload)


class EvidenceValidationTests(unittest.TestCase):
    def test_exact_vietnamese_quote_and_json_input_without_mutation(self) -> None:
        page, payload = fixture()
        before = page.model_dump()
        validated = validate_detection_output(json.dumps(payload), page, expected_detection_version=VERSION)
        self.assertEqual(validated.signals[0].evidence_text, QUOTE)
        self.assertEqual(page.model_dump(), before)

    def test_mismatched_source_identity_hash_or_version_rejected(self) -> None:
        page, original = fixture()
        for field in ("company_id", "page_id", "source_url", "content_hash", "detection_version"):
            payload = copy.deepcopy(original)
            payload[field] = "a" * 64 if field == "content_hash" else "wrong-source"
            with self.subTest(field=field), self.assertRaisesRegex(DetectionValidationError, field):
                validate_detection_output(payload, page, expected_detection_version=VERSION)

    def test_changed_source_text_is_not_accepted_under_old_hash(self) -> None:
        page, payload = fixture()
        page.clean_text += " Changed."
        with self.assertRaisesRegex(DetectionValidationError, "source_content_hash_mismatch"):
            validate_detection_output(payload, page, expected_detection_version=VERSION)

    def test_fabricated_or_paraphrased_quote_rejected(self) -> None:
        page, payload = fixture()
        payload["signals"][0]["evidence_text"] = "Company has approved a training budget."
        with self.assertRaisesRegex(DetectionValidationError, "evidence_text_mismatch"):
            validate_detection_output(payload, page, expected_detection_version=VERSION)

    def test_out_of_bounds_and_wrong_offsets_rejected(self) -> None:
        page, original = fixture()
        for end, code in ((len(page.clean_text) + 1, "out_of_bounds"),
                          (original["signals"][0]["evidence_end"] - 1, "text_mismatch")):
            payload = copy.deepcopy(original)
            payload["signals"][0]["evidence_end"] = end
            with self.subTest(end=end), self.assertRaisesRegex(DetectionValidationError, code):
                validate_detection_output(payload, page, expected_detection_version=VERSION)

    def test_normalized_paraphrase_is_not_exact_unicode_evidence(self) -> None:
        page, payload = fixture()
        payload["signals"][0]["evidence_text"] = unicodedata.normalize("NFD", QUOTE)
        with self.assertRaisesRegex(DetectionValidationError, "evidence_text_mismatch"):
            validate_detection_output(payload, page, expected_detection_version=VERSION)

    def test_missing_source_chunk_result_rejected(self) -> None:
        page, payload = fixture()
        payload.update(signals=[], chunk_results=[])
        with self.assertRaisesRegex(DetectionValidationError, "chunk_coverage_mismatch"):
            validate_detection_output(payload, page, expected_detection_version=VERSION)

    def test_wrong_chunk_text_or_range_rejected(self) -> None:
        for field, value, code in (("text", "wrong", "text_mismatch"),
                                   ("char_start", -1, "range")):
            page, payload = fixture()
            setattr(page.chunks[0], field, value)
            with self.subTest(field=field), self.assertRaisesRegex(DetectionValidationError, code):
                validate_detection_output(payload, page, expected_detection_version=VERSION)

    def test_quote_in_source_but_outside_referenced_chunk_rejected(self) -> None:
        page, payload = fixture()
        page.chunks[0].text = page.clean_text[:10]
        page.chunks[0].char_end = 10
        with self.assertRaisesRegex(DetectionValidationError, "unrelated_evidence_chunk"):
            validate_detection_output(payload, page, expected_detection_version=VERSION)

    def test_cross_chunk_quote_cannot_jump_unread_gap(self) -> None:
        page, payload = fixture()
        start = payload["signals"][0]["evidence_start"]
        split = start + 10
        page.chunks = [
            ContentChunk(chunk_index=0, text=page.clean_text[:split], char_start=0, char_end=split),
            ContentChunk(chunk_index=1, text=page.clean_text[split + 1:],
                         char_start=split + 1, char_end=len(page.clean_text)),
        ]
        payload["chunk_results"].append({"chunk_index": 1, "processing_status": "classified", "error_code": None})
        payload["signals"][0]["chunk_indexes"] = [0, 1]
        with self.assertRaisesRegex(DetectionValidationError, "evidence_chunk_gap"):
            validate_detection_output(payload, page, expected_detection_version=VERSION)

    def test_confidence_cannot_bypass_unapproved_review_policy(self) -> None:
        page, payload = fixture()
        payload["signals"][0].update(review_status="ready", confidence=0.99, confidence_method="model-score")
        with self.assertRaisesRegex(DetectionValidationError, "review_policy_not_approved"):
            validate_detection_output(payload, page, expected_detection_version=VERSION)

    def test_successful_negative_cannot_hide_unread_source_text(self) -> None:
        page, payload = fixture()
        payload["signals"] = []
        page.chunks[0].char_end = 10
        page.chunks[0].text = page.clean_text[:10]
        with self.assertRaisesRegex(DetectionValidationError, "incomplete_source_chunk_coverage"):
            validate_detection_output(payload, page, expected_detection_version=VERSION)

    def test_partial_result_preserves_successful_signal_and_failed_chunk(self) -> None:
        page, payload = fixture()
        split = payload["signals"][0]["evidence_end"]
        page.chunks = [
            ContentChunk(chunk_index=0, text=page.clean_text[:split], char_start=0, char_end=split),
            ContentChunk(chunk_index=1, text=page.clean_text[split:],
                         char_start=split, char_end=len(page.clean_text)),
        ]
        payload["processing_status"] = "failed"
        payload["chunk_results"].append({"chunk_index": 1, "processing_status": "failed", "error_code": "timeout"})
        payload["errors"] = [{"chunk_index": 1, "error_code": "timeout", "retryable": True}]
        result = validate_detection_output(payload, page, expected_detection_version=VERSION)
        self.assertEqual(len(result.signals), 1)
        self.assertEqual(result.processing_status, "failed")

    def test_contiguous_cross_chunk_quote_is_valid(self) -> None:
        page, payload = fixture()
        split = payload["signals"][0]["evidence_start"] + 10
        page.chunks = [
            ContentChunk(chunk_index=0, text=page.clean_text[:split], char_start=0, char_end=split),
            ContentChunk(chunk_index=1, text=page.clean_text[split:],
                         char_start=split, char_end=len(page.clean_text)),
        ]
        payload["chunk_results"].append({"chunk_index": 1, "processing_status": "classified", "error_code": None})
        payload["signals"][0]["chunk_indexes"] = [0, 1]
        result = validate_detection_output(payload, page, expected_detection_version=VERSION)
        self.assertEqual(result.signals[0].evidence_text, QUOTE)


if __name__ == "__main__":
    unittest.main()
