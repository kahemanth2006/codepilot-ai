import logging
import time
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

class RetrievalService:
    """
    Service to retrieve the most relevant code chunks from the vector database 
    for a given user query. Acts as the semantic search engine for the RAG pipeline.
    """

    def __init__(self, embedding_service: Any, vector_store_service: Any):
        """
        Initializes the RetrievalService via dependency injection.

        Args:
            embedding_service: Service to generate vector embeddings (reused).
            vector_store_service: Service to perform similarity search in Qdrant.
        """
        self.embedding_service = embedding_service
        self.vector_store_service = vector_store_service

    def retrieve(self, query: str, repository_path: Optional[str] = None, limit: int = 5) -> Dict[str, Any]:
        """
        Retrieves the top-k most relevant code chunks for a given query.

        Args:
            query (str): The natural language query or code snippet to search for.
            repository_path (Optional[str]): If provided, filters results to a specific repository.
            limit (int): The maximum number of results to retrieve (top-k).

        Returns:
            Dict[str, Any]: A structured response containing the query and ranked results.
        """
        start_time = time.time()
        
        # 1. Validate the query
        if not query or not str(query).strip():
            logger.warning("Empty or invalid query provided to retrieval service.")
            return {
                "query": query,
                "results": []
            }
            
        clean_query = str(query).strip()
        logger.info(
            "Retrieving top %d results for query: '%s'%s",
            limit,
            clean_query,
            f" [Filter: repository={repository_path}]" if repository_path else ""
        )

        try:
            # 2. Generate embedding for the query using the existing model.
            # The LangChain Embeddings interface guarantees an embed_query method.
            query_embedding = self.embedding_service.embeddings_model.embed_query(clean_query)
            
            # Since the current VectorStoreService.search does not natively accept a metadata filter,
            # we expand the search pool to allow post-retrieval filtering if a repository is specified.
            # In a future iteration, we can modify VectorStoreService to push down the filter to Qdrant.
            search_limit = limit * 20 if repository_path else limit
            
            # 3. Search Qdrant
            raw_results = self.vector_store_service.search(
                query_embedding=query_embedding,
                limit=search_limit
            )
            
            # 4. Filter and Format results
            filtered_results = []
            for hit in raw_results:
                payload = hit.get("payload", {})
                hit_repo = payload.get("repository_path")
                
                # Apply repository filter
                if repository_path and hit_repo != repository_path:
                    continue
                    
                # Format result according to requirements
                filtered_results.append({
                    "score": hit.get("score"),
                    "repository_path": hit_repo,
                    "file_path": payload.get("file_path"),
                    "chunk_index": payload.get("chunk_index"),
                    "content": payload.get("content")
                })
                
                # Break early if we hit our target top-k
                if len(filtered_results) >= limit:
                    break
                    
            # 5. Results are already ranked by similarity score descending directly from Qdrant.
            
            duration = time.time() - start_time
            logger.info("Retrieval completed in %.4fs. Retrieved %d chunks.", duration, len(filtered_results))
            
            # 6. Return top-k results
            return {
                "query": clean_query,
                "results": filtered_results
            }
            
        except Exception as e:
            logger.error("Error during semantic retrieval: %s", str(e))
            # Return gracefully with an empty list upon failure, preserving the API contract
            return {
                "query": clean_query,
                "results": []
            }
