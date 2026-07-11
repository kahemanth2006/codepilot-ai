from typing import Any, Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.rag.engine import RAGEngine

router = APIRouter(
    prefix="/search",
    tags=["Search"]
)

class SearchQuery(BaseModel):
    query: str
    repository_id: Optional[int] = None
    limit: int = 5

def get_rag_engine() -> Any:
    """
    Dependency provider for RAGEngine.
    """
    from app.services.embedding_service import EmbeddingService
    from app.services.vector_store_service import VectorStoreService
    from app.services.retrieval_service import RetrievalService
    from app.services.generation_service import GenerationService
    
    embedding_service = EmbeddingService()
    vector_store_service = VectorStoreService()
    retrieval_service = RetrievalService(embedding_service, vector_store_service)
    generation_service = GenerationService()
    
    return RAGEngine(retrieval_service, generation_service)

@router.post("/", status_code=status.HTTP_200_OK)
def perform_search(
    request: SearchQuery,
    db: Session = Depends(get_db),
    rag_engine: Any = Depends(get_rag_engine),
):
    repository_path = None
    if request.repository_id:
        from app.models.repository import Repository
        repo = db.query(Repository).filter(Repository.id == request.repository_id).first()
        if not repo:
            raise HTTPException(status_code=404, detail="Repository not found")
        
        # Determine the repository path using same logic as cloning
        repository_name = repo.github_url.rstrip("/").split("/")[-1].replace(".git", "")
        from pathlib import Path
        base_path = Path("repositories").resolve()
        repository_path = str(base_path / repository_name)
    
    try:
        result = rag_engine.query(
            question=request.query,
            repository_path=repository_path,
            limit=request.limit
        )
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
