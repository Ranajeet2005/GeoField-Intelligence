from sqlalchemy.orm import Session

from app.models.survey import Survey


class SurveyRepository:

    @staticmethod
    def create(db: Session, survey_data: dict):
        survey = Survey(**survey_data)

        db.add(survey)
        db.commit()
        db.refresh(survey)

        return survey

    @staticmethod
    def get_by_id(db: Session, survey_id: int):
        return db.query(Survey).filter(
            Survey.id == survey_id
        ).first()

    @staticmethod
    def get_all(db: Session, skip: int = 0, limit: int = 50):
        return db.query(Survey).order_by(
            Survey.created_at.desc()
        ).offset(skip).limit(limit).all()

    @staticmethod
    def get_by_project(db: Session, project_id: int):
        return db.query(Survey).filter(
            Survey.project_id == project_id
        ).all()

    @staticmethod
    def update(db: Session, survey: Survey, updates: dict):
        for field, value in updates.items():
            setattr(survey, field, value)

        db.commit()
        db.refresh(survey)

        return survey

    @staticmethod
    def delete(db: Session, survey: Survey):
        db.delete(survey)
        db.commit()