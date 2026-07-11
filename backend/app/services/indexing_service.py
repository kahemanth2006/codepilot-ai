import logging
import time
from pathlib import Path
from typing import Dict, Any

logger = logging.getLogger(__name__)


class IndexingException(Exception):
    """Custom exception for repository indexing failures."""
    pass


class RepositoryIndexingService:
    """
    Orchestrates the complete indexing workflow for a repository.
    """

    def __init__(
        self,
        git_service: Any,
        file_reader_service: Any,
        chunking_service: Any,
        embedding_service: Any,
        vector_store_service: Any,
        db_session: Any
    ):
        self.git_service = git_service
        self.file_reader_service = file_reader_service
        self.chunking_service = chunking_service
        self.embedding_service = embedding_service
        self.vector_store_service = vector_store_service
        self.db_session = db_session

    def index_repository(self, repository: Any) -> Dict[str, Any]:
        """
        Executes the complete indexing pipeline.
        """
        start_time = time.time()

        logger.info(
            "Starting indexing pipeline for repository: %s (URL: %s)",
            repository.name,
            repository.github_url
        )

        try:
            # Step 1 - Clone Repository
            clone_path = self._clone(repository)
            logger.info("Repository cloned to %s", clone_path)

            # Step 2 - Read Files
            files = self._read(clone_path)
            num_files = len(files)
            logger.info("Read %d files", num_files)

            # Step 3 - Chunk Files
            chunks = self._chunk(files, str(clone_path))
            num_chunks = len(chunks)
            logger.info("Generated %d chunks", num_chunks)

            del files

            # Step 4 - Generate Embeddings
            embeddings = self._embed(chunks)
            num_embeddings = len(embeddings)
            logger.info("Generated %d embeddings", num_embeddings)

            del chunks

            # Step 5 - Store Embeddings
            self._store(embeddings)

            del embeddings

            # Step 6 - Update Database
            self._mark_complete(repository)

            duration = time.time() - start_time

            logger.info(
                "Repository %s indexed successfully in %.2f seconds",
                repository.name,
                duration
            )

            return {
                "repository": repository.name,
                "status": "indexed",
                "files": num_files,
                "chunks": num_chunks,
                "embeddings": num_embeddings,
                "vectors": num_embeddings,
                "duration_seconds": round(duration, 2),
            }

        except Exception as e:
            logger.exception("Indexing failed.")

            self.db_session.rollback()

            raise IndexingException(
                f"Failed to index repository '{repository.name}': {e}"
            ) from e

    def _clone(self, repository: Any):
        """
        Clone GitHub repository.
        """
        logger.info("Cloning repository...")

        clone_path = self.git_service.clone(repository.github_url)

        logger.info("Clone path returned: %s", clone_path)

        return clone_path

    def _read(self, clone_path):
        """
        Read repository files.
        """
        logger.info("=" * 70)
        logger.info("READ STEP STARTED")

        directory = Path(clone_path)

        logger.info("CLONE PATH: %s", clone_path)
        logger.info("ABSOLUTE PATH: %s", directory.resolve())
        logger.info("PATH EXISTS: %s", directory.exists())
        logger.info("IS DIRECTORY: %s", directory.is_dir())

        if directory.exists():
            logger.info("ROOT DIRECTORY CONTENTS:")

            try:
                for item in directory.iterdir():
                    logger.info(
                        " - %s (%s)",
                        item.name,
                        "DIR" if item.is_dir() else "FILE"
                    )
            except Exception as e:
                logger.exception("Failed listing directory: %s", e)

        logger.info("=" * 70)

        files = self.file_reader_service.read_directory(clone_path)

        logger.info("FILES RETURNED BY FILEREADER: %d", len(files))

        if files:
            logger.info("FIRST FILE: %s", files[0]["path"])

        logger.info("=" * 70)

        return files

    def _chunk(self, files, repository_path):
        """
        Chunk source code.
        """
        logger.info("Chunking source code...")

        return self.chunking_service.chunk_repository(
            files,
            repository_path=repository_path
        )

    def _embed(self, chunks):
        """
        Generate embeddings.
        """
        logger.info("Generating embeddings...")

        return self.embedding_service.generate_embeddings(chunks)

    def _store(self, embeddings):
        """
        Store embeddings into Qdrant.
        """
        logger.info("Storing embeddings into Qdrant...")

        self.vector_store_service.store_embeddings(embeddings)

    def _mark_complete(self, repository):
        """
        Mark repository as indexed.
        """
        logger.info("Updating repository status...")

        repository.indexed = True

        self.db_session.add(repository)
        self.db_session.commit()

        logger.info("Repository marked as indexed.")