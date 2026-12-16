
from fastapi import APIRouter

from app.api import (
    auth,
    projects,
    surveys,
    gis,
    analytics,
    ai,
    ml,
    workers,
)

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(projects.router)
api_router.include_router(surveys.router)
api_router.include_router(gis.router)
api_router.include_router(analytics.router)
api_router.include_router(ai.router)
api_router.include_router(ml.router)
api_router.include_router(workers.router)
