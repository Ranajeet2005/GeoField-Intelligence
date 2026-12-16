from sqlalchemy.orm import Session

from app.models.project import Project


def create_project(db: Session, project_data: dict, user_id: int):
    project = Project(
        **project_data,
        created_by_id=user_id
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    return project


def get_project_by_id(db: Session, project_id: int):
    return db.query(Project).filter(
        Project.id == project_id
    ).first()


def get_all_projects(db: Session):
    return db.query(Project).order_by(
        Project.created_at.desc()
    ).all()