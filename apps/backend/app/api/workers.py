
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database.session import get_db
from app.api.deps import get_current_user, require_roles
from app.models.worker import Worker
from app.models.worker_assignment import WorkerAssignment
from app.models.project import Project
from app.schemas.worker import (
    WorkerCreate,
    WorkerUpdate,
    WorkerOut,
    WorkerAssignmentCreate,
    WorkerAssignmentOut,
)

router = APIRouter(
    prefix="/workers",
    tags=["Workers"],
)


# --------------------------------------------------
# CREATE WORKER
# --------------------------------------------------

@router.post(
    "/",
    response_model=WorkerOut,
    status_code=status.HTTP_201_CREATED,
)
def create_worker(
    payload: WorkerCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "project_manager")),
):
    worker = Worker(
        full_name=payload.full_name,
        email=str(payload.email).lower(),
        phone=payload.phone,
        employee_code=payload.employee_code,
        designation=payload.designation,
        notes=payload.notes,
    )

    db.add(worker)

    try:
        db.commit()
        db.refresh(worker)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Email or employee code already exists.",
        )

    return worker


# --------------------------------------------------
# LIST WORKERS
# --------------------------------------------------

@router.get("/", response_model=list[WorkerOut])
def list_workers(
    active_only: bool = True,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    query = db.query(Worker)

    if active_only:
        query = query.filter(Worker.is_active.is_(True))

    return query.order_by(Worker.id.desc()).all()


# --------------------------------------------------
# GET WORKER BY ID
# --------------------------------------------------

@router.get("/{worker_id}", response_model=WorkerOut)
def get_worker(
    worker_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    worker = db.get(Worker, worker_id)

    if not worker:
        raise HTTPException(
            status_code=404,
            detail="Worker not found.",
        )

    return worker


# --------------------------------------------------
# UPDATE WORKER
# --------------------------------------------------

@router.patch("/{worker_id}", response_model=WorkerOut)
def update_worker(
    worker_id: int,
    payload: WorkerUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "project_manager")),
):
    worker = db.get(Worker, worker_id)

    if not worker:
        raise HTTPException(
            status_code=404,
            detail="Worker not found.",
        )

    updates = payload.model_dump(exclude_unset=True)

    for field, value in updates.items():
        setattr(worker, field, value)

    try:
        db.commit()
        db.refresh(worker)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Could not update worker.",
        )

    return worker


# --------------------------------------------------
# DEACTIVATE WORKER
# --------------------------------------------------

@router.delete("/{worker_id}")
def deactivate_worker(
    worker_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "project_manager")),
):
    worker = db.get(Worker, worker_id)

    if not worker:
        raise HTTPException(
            status_code=404,
            detail="Worker not found.",
        )

    worker.is_active = False
    worker.status = "inactive"

    db.commit()

    return {
        "message": "Worker deactivated successfully.",
        "worker_id": worker.id,
    }


# --------------------------------------------------
# ASSIGN WORKER TO PROJECT
# --------------------------------------------------

@router.post(
    "/assignments",
    response_model=WorkerAssignmentOut,
    status_code=status.HTTP_201_CREATED,
)
def assign_worker(
    payload: WorkerAssignmentCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "project_manager")),
):
    worker = db.get(Worker, payload.worker_id)

    if not worker or not worker.is_active:
        raise HTTPException(
            status_code=404,
            detail="Active worker not found.",
        )

    project = db.get(Project, payload.project_id)

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found.",
        )

    assignment = WorkerAssignment(
        worker_id=payload.worker_id,
        project_id=payload.project_id,
        role=payload.role,
        status="assigned",
    )

    db.add(assignment)

    try:
        db.commit()
        db.refresh(assignment)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="This worker is already assigned to this project.",
        )

    return assignment


# --------------------------------------------------
# LIST WORKER ASSIGNMENTS
# --------------------------------------------------

@router.get(
    "/{worker_id}/assignments",
    response_model=list[WorkerAssignmentOut],
)
def list_worker_assignments(
    worker_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    worker = db.get(Worker, worker_id)

    if not worker:
        raise HTTPException(
            status_code=404,
            detail="Worker not found.",
        )

    return (
        db.query(WorkerAssignment)
        .filter(WorkerAssignment.worker_id == worker_id)
        .order_by(WorkerAssignment.id.desc())
        .all()
    )


# --------------------------------------------------
# REMOVE WORKER ASSIGNMENT
# --------------------------------------------------

@router.delete("/assignments/{assignment_id}")
def remove_worker_assignment(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "project_manager")),
):
    assignment = db.get(WorkerAssignment, assignment_id)

    if not assignment:
        raise HTTPException(
            status_code=404,
            detail="Assignment not found.",
        )

    db.delete(assignment)
    db.commit()

    return {
        "message": "Worker assignment removed successfully.",
        "assignment_id": assignment_id,
    }
