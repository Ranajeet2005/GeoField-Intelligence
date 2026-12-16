from sqlalchemy.orm import Session

from app.models.worker import Worker


class WorkerRepository:

    @staticmethod
    def create(db: Session, worker_data: dict) -> Worker:
        worker = Worker(**worker_data)

        db.add(worker)
        db.commit()
        db.refresh(worker)

        return worker

    @staticmethod
    def get_by_id(db: Session, worker_id: int):
        return db.query(Worker).filter(
            Worker.id == worker_id
        ).first()

    @staticmethod
    def get_by_email(db: Session, email: str):
        return db.query(Worker).filter(
            Worker.email == email
        ).first()

    @staticmethod
    def get_by_employee_code(db: Session, employee_code: str):
        return db.query(Worker).filter(
            Worker.employee_code == employee_code
        ).first()

    @staticmethod
    def get_all(db: Session, skip: int = 0, limit: int = 50):
        return db.query(Worker).order_by(
            Worker.created_at.desc()
        ).offset(skip).limit(limit).all()

    @staticmethod
    def update(db: Session, worker: Worker, updates: dict):
        for field, value in updates.items():
            setattr(worker, field, value)

        db.commit()
        db.refresh(worker)

        return worker

    @staticmethod
    def deactivate(db: Session, worker: Worker):
        worker.is_active = False
        worker.status = "inactive"

        db.commit()

        return worker

    @staticmethod
    def delete(db: Session, worker: Worker):
        db.delete(worker)
        db.commit()