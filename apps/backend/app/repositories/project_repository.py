from sqlalchemy.orm import Session

from app.models.project import Project


class ProjectRepository:

    @staticmethod
    def create(db: Session, project_data: dict):
        project = Project(**project_data)

        db.add(project)
        db.commit()
        db.refresh(project)

        return project

    @staticmethod
    def get_by_id(db: Session, project_id: int):
        return db.query(Project).filter(
            Project.id == project_id
        ).first()

    @staticmethod
    def get_all(db: Session, skip: int = 0, limit: int = 50):
        return db.query(Project).order_by(
            Project.created_at.desc()
        ).offset(skip).limit(limit).all()

    @staticmethod
    def update(db: Session, project: Project, updates: dict):
        for field, value in updates.items():
            setattr(project, field, value)

        db.commit()
        db.refresh(project)

        return project

    @staticmethod
    def delete(db: Session, project: Project):
        db.delete(project)
        db.commit()