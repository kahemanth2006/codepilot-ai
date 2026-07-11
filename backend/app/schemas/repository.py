from pydantic import BaseModel, HttpUrl
from datetime import datetime


class RepositoryCreate(BaseModel):
    name: str
    github_url: HttpUrl
    branch: str = "main"


class RepositoryResponse(BaseModel):
    id: int
    name: str
    github_url: str
    branch: str
    indexed: bool
    created_at: datetime
    updated_at: datetime

    model_config = {
        "from_attributes": True
    }