from fastapi import APIRouter

from app.api.endpoints import jobs

api_router = APIRouter(prefix="/api")
api_router.include_router(jobs.router)
