from pydantic import BaseModel, Field, ConfigDict


class SurveyCreate(BaseModel):

    title: str = Field(
        min_length=2,
        max_length=180
    )

    survey_type: str = "general"

    notes: str | None = None

    latitude: float | None = Field(
        default=None,
        ge=-90,
        le=90
    )

    longitude: float | None = Field(
        default=None,
        ge=-180,
        le=180
    )

    extra_data: dict | None = None


class SurveyOut(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    id: int
    title: str
    survey_type: str
    notes: str | None
    latitude: float | None
    longitude: float | None
    status: str
    project_id: int
    submitted_by_id: int