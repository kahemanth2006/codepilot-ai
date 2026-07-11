import os
import logging
from typing import List, Dict, Any, Optional

try:
    from qdrant_client import QdrantClient
    from qdrant_client.http.models import Distance, VectorParams, PointStruct, UpdateStatus, Filter, FieldCondition, MatchValue
except ImportError:
    QdrantClient = None
    Distance = None
    VectorParams = None
    PointStruct = None
    UpdateStatus = None
    Filter = None
    FieldCondition = None
    MatchValue = None

logger = logging.getLogger(__name__)

class VectorStoreService:
    """
    Service for managing interactions with the vector database (Qdrant).
    """

    def __init__(self, client: Optional['QdrantClient'] = None):
        """
        Initializes the VectorStoreService.

        Args:
            client (Optional[QdrantClient]): An optional pre-instantiated QdrantClient.
                If provided, overrides environment variable configurations. This enables
                dependency injection for testing or dynamic configuration.
        """
        # Load configuration from environment variables
        self.host = os.getenv("QDRANT_HOST", "localhost")
        self.port = int(os.getenv("QDRANT_PORT", 6333))
        self.api_key = os.getenv("QDRANT_API_KEY", None)
        self.collection_name = os.getenv("QDRANT_COLLECTION", "codepilot_collection")
        
        # 384 is the output dimension size of sentence-transformers/all-MiniLM-L6-v2
        self.vector_size = 384  
        
        self.client = client
        if self.client is None:
            self._initialize_client()

    def _initialize_client(self):
        """
        Initializes the Qdrant client using environment variables.
        Gracefully handles network/initialization failures.
        """
        if QdrantClient is None:
            raise ImportError("qdrant-client is not installed. Please install it to use VectorStoreService.")

        try:
            logger.info("Connecting to Qdrant at %s:%s", self.host, self.port)
            
            # Using API key generally implies a Cloud or secured instance.
            # A URL parameter is preferred for Qdrant Cloud.
            if self.api_key:
                url = os.getenv("QDRANT_URL", f"https://{self.host}:{self.port}")
                self.client = QdrantClient(
                    url=url,
                    api_key=self.api_key,
                )
            else:
                self.client = QdrantClient(host=self.host, port=self.port)
            
            logger.info("Successfully connected to Qdrant.")
        except Exception as e:
            logger.error("Failed to connect to Qdrant: %s", str(e))
            raise e

    def initialize_collection(self):
        """
        Creates the collection if it does not already exist.
        Configures the collection to use Cosine distance and the correct vector size.
        """
        try:
            collections_response = self.client.get_collections()
            collection_names = [collection.name for collection in collections_response.collections]

            if self.collection_name not in collection_names:
                logger.info("Creating new Qdrant collection: %s", self.collection_name)
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(size=self.vector_size, distance=Distance.COSINE),
                )
                logger.info("Collection '%s' created successfully.", self.collection_name)
            else:
                logger.info("Qdrant collection '%s' already exists.", self.collection_name)
        except Exception as e:
            logger.error("Failed to initialize collection: %s", str(e))
            raise e

    def store_embeddings(self, embeddings: List[Dict[str, Any]], batch_size: int = 100):
        """
        Upserts a batch of embeddings into the Qdrant collection.

        Args:
            embeddings (List[Dict[str, Any]]): List of embedding dictionaries from EmbeddingService.
            batch_size (int): The number of vectors to upload in a single batch.
        """
        if not embeddings:
            logger.warning("No embeddings provided for storage.")
            return

        points = []
        for item in embeddings:
            # We assume item["id"] is a valid UUID string
            payload = item.get("metadata", {}).copy()
            payload["content"] = item.get("content", "")
            
            points.append(
                PointStruct(
                    id=item["id"],
                    vector=item["embedding"],
                    payload=payload
                )
            )

        try:
            total_points = len(points)
            logger.info("Upserting %d points into collection '%s' in batches of %d...", 
                        total_points, self.collection_name, batch_size)
            
            # Upsert in batches to avoid network limits
            for i in range(0, total_points, batch_size):
                batch = points[i:i + batch_size]
                operation_info = self.client.upsert(
                    collection_name=self.collection_name,
                    wait=True,
                    points=batch
                )
                if operation_info.status != UpdateStatus.COMPLETED:
                    logger.warning("Batch upsert may not have completed successfully. Status: %s", operation_info.status)
                
            logger.info("Successfully stored all %d embeddings.", total_points)
        except Exception as e:
            logger.error("Failed to store embeddings: %s", str(e))
            raise e

    def delete_repository(self, repository_path: str):
        """
        Deletes all stored embeddings associated with a specific repository path.

        Args:
            repository_path (str): The repository path to match for deletion.
        """
        try:
            logger.info("Deleting repository from vector store: %s", repository_path)
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=Filter(
                    must=[
                        FieldCondition(
                            key="repository_path",
                            match=MatchValue(value=repository_path)
                        )
                    ]
                )
            )
            logger.info("Successfully deleted repository embeddings for %s.", repository_path)
        except Exception as e:
            logger.error("Failed to delete repository %s: %s", repository_path, str(e))
            raise e

    def search(self, query_embedding: List[float], limit: int = 5) -> List[Dict[str, Any]]:
        """
        Searches the vector store for the most similar embeddings.

        Args:
            query_embedding (List[float]): The vector embedding of the search query.
            limit (int): The maximum number of results to return.

        Returns:
            List[Dict[str, Any]]: A list of search results including payloads and scores.
        """
        try:
            logger.info("Searching Qdrant collection '%s' with limit %d", self.collection_name, limit)
            search_result = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                limit=limit
            )
            
            results = []
            for hit in search_result:
                results.append({
                    "id": hit.id,
                    "score": hit.score,
                    "payload": hit.payload
                })
            
            logger.info("Search completed, found %d results.", len(results))
            return results
        except Exception as e:
            logger.error("Failed to execute search: %s", str(e))
            raise e
