from pydantic import BaseModel, Field, ConfigDict


class ProjectCreate(BaseModel):

    name: str = Field(
        min_length=2,
        max_length=180
    )

    description: str | None = None

    location: str | None = None

    status: str = "planned"


class ProjectOut(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    id: int
    name: str
    description: str | None
    location: str | None
    status: str
    created_by_id: int