from typing import Dict, Any, Optional

class RAGEngine:
    """
    RAG Engine that coordinates Retrieval and Generation.
    """

    def __init__(self, retrieval_service: Any, generation_service: Any):
        self.retrieval_service = retrieval_service
        self.generation_service = generation_service

    def query(self, question: str, repository_path: Optional[str] = None, limit: int = 5) -> Dict[str, Any]:
        """
        Executes the RAG pipeline.
        """
        
        # 1. Retrieve relevant contexts
        retrieval_response = self.retrieval_service.retrieve(
            query=question,
            repository_path=repository_path,
            limit=limit
        )
        
        contexts = retrieval_response.get("results", [])
        
        # 2. Generate answer
        generation_response = self.generation_service.generate(
            question=question,
            contexts=contexts
        )
        
        return generation_response
