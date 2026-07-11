from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends

from app.api.dependencies import get_db
from app.models.repository import Repository
from app.schemas.repository import RepositoryCreate, RepositoryResponse
from app.services.git_service import GitService

router = APIRouter(
    prefix="/repositories",
    tags=["Repositories"]
)


@router.post("/", response_model=RepositoryResponse)
def create_repository(
    repository: RepositoryCreate,
    db: Session = Depends(get_db)
):
    # Save repository details to PostgreSQL
    db_repository = Repository(
        name=repository.name,
        github_url=str(repository.github_url),
        branch=repository.branch
    )

    db.add(db_repository)
    db.commit()
    db.refresh(db_repository)

    # Clone the GitHub repository
    git_service = GitService()

    clone_path = git_service.clone(
        str(repository.github_url)
    )

    print(f"Repository cloned to: {clone_path}")

    return db_repository


@router.get("/", response_model=list[RepositoryResponse])
def get_repositories(
    db: Session = Depends(get_db)
):
    repositories = db.query(Repository).all()
    return repositories