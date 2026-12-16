from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.api.deps import get_current_user
from app.ml.predict import assess_survey_quality

router = APIRouter(prefix="/ml", tags=["Machine Learning"])


class SurveyQualityRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    notes: str | None = None
    extra_data: dict | None = None


@router.post("/assess-survey")
def assess_survey(
    payload: SurveyQualityRequest,
    current_user=Depends(get_current_user)
):
    result = assess_survey_quality(
        latitude=payload.latitude,
        longitude=payload.longitude,
        notes=payload.notes,
        extra_data=payload.extra_data
    )

    return result