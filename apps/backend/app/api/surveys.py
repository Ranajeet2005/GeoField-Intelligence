
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.project import Project
from app.models.survey import Survey
from app.models.user import User
from app.schemas.survey import SurveyCreate, SurveyOut
from app.api.deps import get_current_user

router = APIRouter(tags=["Surveys"])


@router.post(
    "/projects/{project_id}/surveys",
    response_model=SurveyOut,
    status_code=201
)
def create_survey(
    project_id: int,
    payload: SurveyCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    project = db.get(Project, project_id)

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    survey = Survey(
        **payload.model_dump(),
        project_id=project_id,
        submitted_by_id=user.id
    )

    db.add(survey)
    db.commit()
    db.refresh(survey)

    return survey


@router.get(
    "/projects/{project_id}/surveys",
    response_model=list[SurveyOut]
)
def list_surveys(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    if not db.get(Project, project_id):
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return (
        db.query(Survey)
        .filter(Survey.project_id == project_id)
        .order_by(Survey.created_at.desc())
        .all()
    )


@router.get(
    "/surveys/{survey_id}",
    response_model=SurveyOut
)
def get_survey(
    survey_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    survey = db.get(Survey, survey_id)

    if not survey:
        raise HTTPException(
            status_code=404,
            detail="Survey not found"
        )

    return survey
