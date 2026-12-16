"""Detection contracts and source validation; no provider calls or scoring policy."""

from app.detection.schema import DetectionOutput
from app.detection.validation import DetectionValidationError, validate_detection_output
from app.detection.candidates import ChunkAssessment, materialize_assessment
from app.detection.prompt import ChunkResponseError, build_chunk_messages, parse_chunk_response
from app.detection.rules import assess_rules
from app.detection.engine import RulesPageDetector
from app.detection.schema import DetectionOutputV2

__all__ = [
    "DetectionOutput", "DetectionValidationError", "validate_detection_output",
    "ChunkAssessment", "materialize_assessment", "ChunkResponseError",
    "build_chunk_messages", "parse_chunk_response", "assess_rules",
    "RulesPageDetector", "DetectionOutputV2",
]
