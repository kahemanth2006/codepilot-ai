from fastapi import APIRouter

from app.api.v1.repositories import router as repository_router
from app.api.v1.indexing import router as indexing_router
from app.api.v1.search import router as search_router

api_router = APIRouter()

api_router.include_router(repository_router)
api_router.include_router(indexing_router)
api_router.include_router(search_router)