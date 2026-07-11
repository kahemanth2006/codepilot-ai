from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.models.repository import Repository

router = APIRouter(
    prefix="/repositories",
    tags=["Indexing"]
)


def get_indexing_service(db: Session = Depends(get_db)) -> Any:
    """
    Dependency provider for RepositoryIndexingService.
    """
    print("Creating indexing service...")

    from app.services.git_service import GitService
    from app.services.file_reader import FileReaderService
    from app.services.chunking_service import ChunkingService
    from app.services.embedding_service import EmbeddingService
    from app.services.vector_store_service import VectorStoreService
    from app.services.indexing_service import RepositoryIndexingService

    git_service = GitService()
    file_reader_service = FileReaderService()
    chunking_service = ChunkingService()
    embedding_service = EmbeddingService()
    vector_store_service = VectorStoreService()

    print("All services initialized.")

    return RepositoryIndexingService(
        git_service=git_service,
        file_reader_service=file_reader_service,
        chunking_service=chunking_service,
        embedding_service=embedding_service,
        vector_store_service=vector_store_service,
        db_session=db,
    )


@router.post(
    "/{repository_id}/index",
    status_code=status.HTTP_200_OK,
)
def start_repository_indexing(
    repository_id: int,
    db: Session = Depends(get_db),
    indexing_service: Any = Depends(get_indexing_service),
):
    """
    Starts repository indexing.
    """

    print("=" * 60)
    print(f"Received indexing request for Repository ID: {repository_id}")

    repository = (
        db.query(Repository)
        .filter(Repository.id == repository_id)
        .first()
    )

    if repository is None:
        print("Repository not found.")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found",
        )

    print(f"Repository Name : {repository.name}")
    print(f"GitHub URL      : {repository.github_url}")
    print(f"Branch          : {repository.branch}")
    print(f"Already Indexed : {repository.indexed}")

    if repository.indexed:
        print("Repository already indexed. Running indexing again...")

    try:
        print("\nSTEP 1: Calling RepositoryIndexingService...\n")

        result = indexing_service.index_repository(repository)

        print("\nSTEP 2: RepositoryIndexingService finished successfully.")
        print("=" * 60)

        return result

    except Exception as e:
        print("=" * 60)
        print("INDEXING FAILED")
        print(type(e).__name__)
        print(str(e))
        print("=" * 60)

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )