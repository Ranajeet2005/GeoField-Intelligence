from sqlalchemy.orm import Session

from app.models.worker_assignment import WorkerAssignment


class WorkerAssignmentRepository:

    @staticmethod
    def create(db: Session, assignment_data: dict):
        assignment = WorkerAssignment(**assignment_data)

        db.add(assignment)
        db.commit()
        db.refresh(assignment)

        return assignment

    @staticmethod
    def get_by_id(db: Session, assignment_id: int):
        return db.query(WorkerAssignment).filter(
            WorkerAssignment.id == assignment_id
        ).first()

    @staticmethod
    def get_by_worker(db: Session, worker_id: int):
        return db.query(WorkerAssignment).filter(
            WorkerAssignment.worker_id == worker_id
        ).all()

    @staticmethod
    def get_by_project(db: Session, project_id: int):
        return db.query(WorkerAssignment).filter(
            WorkerAssignment.project_id == project_id
        ).all()

    @staticmethod
    def get_existing(db: Session, worker_id: int, project_id: int):
        return db.query(WorkerAssignment).filter(
            WorkerAssignment.worker_id == worker_id,
            WorkerAssignment.project_id == project_id
        ).first()

    @staticmethod
    def delete(db: Session, assignment: WorkerAssignment):
        db.delete(assignment)
        db.commit()