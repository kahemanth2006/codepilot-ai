import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Service for generating vector embeddings from text chunks.
    """

    def __init__(
        self,
        embedding_model: Optional[Any] = None,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
        batch_size: int = 64,
        device: str = "cpu",
    ):

        self.model_name = model_name
        self.batch_size = batch_size
        self.device = device
        self._embeddings_model = embedding_model

    @property
    def embeddings_model(self):

        if self._embeddings_model is None:

            from langchain_community.embeddings import HuggingFaceEmbeddings

            logger.info(f"Loading model {self.model_name}")

            self._embeddings_model = HuggingFaceEmbeddings(
                model_name=self.model_name,
                model_kwargs={
                    "device": self.device
                },
                encode_kwargs={
                    "batch_size": self.batch_size,
                    "show_progress_bar": True,
                },
            )

        return self._embeddings_model

    def generate_embeddings(
        self,
        chunks: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:

        if not chunks:
            return []

        valid_chunks = [
            c for c in chunks
            if c.get("content", "").strip()
        ]

        logger.info(f"Chunks to embed : {len(valid_chunks)}")

        texts = [c["content"] for c in valid_chunks]

        all_embeddings = []

        total = len(texts)

        for start in range(0, total, self.batch_size):

            end = min(start + self.batch_size, total)

            logger.info(
                f"Embedding batch {start} -> {end} / {total}"
            )

            batch = texts[start:end]

            embeddings = self.embeddings_model.embed_documents(batch)

            all_embeddings.extend(embeddings)

        result = []

        for chunk, embedding in zip(valid_chunks, all_embeddings):

            result.append(
                {
                    "id": chunk.get("id"),
                    "embedding": embedding,
                    "metadata": {
                        "repository_path": chunk.get("repository_path"),
                        "file_path": chunk.get("file_path"),
                        "extension": chunk.get("extension"),
                        "chunk_index": chunk.get("chunk_index"),
                        "total_chunks": chunk.get("total_chunks"),
                        "start_character": chunk.get("start_character"),
                        "end_character": chunk.get("end_character"),
                    },
                    "content": chunk.get("content"),
                }
            )

        logger.info(f"Generated {len(result)} embeddings")

        return result