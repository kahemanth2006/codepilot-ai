from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.api.v1 import api_router
from app.database.database import init_db

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Initializing database...")
    init_db()
    print("Database initialized.")
    yield

app = FastAPI(
    title="CodePilot AI",
    lifespan=lifespan
)

app.include_router(api_router, prefix="/api/v1")

@app.get("/health")
def health():
    return {"status": "ok"}