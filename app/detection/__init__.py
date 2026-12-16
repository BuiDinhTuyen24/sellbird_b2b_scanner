"""Detection contracts and source validation; no provider calls or scoring policy."""

from app.detection.schema import DetectionOutput
from app.detection.validation import DetectionValidationError, validate_detection_output

__all__ = ["DetectionOutput", "DetectionValidationError", "validate_detection_output"]
