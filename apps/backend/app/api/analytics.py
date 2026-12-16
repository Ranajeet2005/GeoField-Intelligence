from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.project import Project
from app.models.survey import Survey
from app.models.user import User

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview")
def get_overview(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    project_count = db.query(func.count(Project.id)).scalar() or 0
    survey_count = db.query(func.count(Survey.id)).scalar() or 0
    user_count = db.query(func.count(User.id)).scalar() or 0

    return {
        "total_projects": project_count,
        "total_surveys": survey_count,
        "total_users": user_count
    }


@router.get("/surveys/status")
def get_survey_status_counts(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    rows = (
        db.query(Survey.status, func.count(Survey.id))
        .group_by(Survey.status)
        .all()
    )

    return {
        "status_counts": [
            {"status": status, "count": count}
            for status, count in rows
        ]
    }