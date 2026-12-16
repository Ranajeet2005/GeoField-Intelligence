from sqlalchemy.orm import Session

from app.models.survey import Survey


def create_survey(db: Session, survey_data: dict, user_id: int):
    survey = Survey(
        **survey_data,
        submitted_by_id=user_id
    )

    db.add(survey)
    db.commit()
    db.refresh(survey)

    return survey


def get_survey_by_id(db: Session, survey_id: int):
    return db.query(Survey).filter(
        Survey.id == survey_id
    ).first()


def get_all_surveys(db: Session):
    return db.query(Survey).order_by(
        Survey.created_at.desc()
    ).all()