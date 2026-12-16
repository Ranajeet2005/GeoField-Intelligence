from typing import Any


def assess_survey_quality(
    latitude: float,
    longitude: float,
    notes: str | None = None,
    extra_data: dict[str, Any] | None = None
) -> dict:
    issues = []

    if not -90 <= latitude <= 90:
        issues.append("Invalid latitude")

    if not -180 <= longitude <= 180:
        issues.append("Invalid longitude")

    if latitude == 0 and longitude == 0:
        issues.append("GPS location is set to zero coordinates")

    if not notes or len(notes.strip()) < 5:
        issues.append("Survey notes are missing or too short")

    if extra_data is not None and not isinstance(extra_data, dict):
        issues.append("Extra data must be a JSON object")

    score = max(0, 100 - len(issues) * 25)

    return {
        "quality_score": score,
        "is_valid": len(issues) == 0,
        "issues": issues,
        "assessment_method": "rule_based_baseline"
    }