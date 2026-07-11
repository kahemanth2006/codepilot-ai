import logging
import uuid
from typing import List, Dict, Any

from langchain_text_splitters import RecursiveCharacterTextSplitter


logger = logging.getLogger(__name__)


class ChunkingService:
    """
    Service for chunking repository files into smaller chunks
    for embedding generation.
    """


    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ):

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap
        )


    def chunk_repository(
        self,
        files: List[Dict[str, Any]],
        repository_path: str = ""
    ) -> List[Dict[str, Any]]:

        """
        Convert all repository files into chunks.
        """


        print("\n========== CHUNKING DEBUG ==========")

        print(
            "FILES RECEIVED:",
            len(files)
        )


        for file in files[:5]:

            print(
                "FILE TYPE:",
                type(file)
            )

            if isinstance(file, dict):

                print(
                    "FILE KEYS:",
                    file.keys()
                )

                print(
                    "FILE NAME:",
                    file.get("filename")
                )

                print(
                    "CONTENT LENGTH:",
                    len(
                        file.get(
                            "content",
                            ""
                        )
                    )
                )

            else:

                print(
                    "INVALID FILE OBJECT:",
                    file
                )


        print(
            "====================================\n"
        )


        all_chunks = []


        for file_data in files:

            if not isinstance(file_data, dict):

                logger.warning(
                    "Skipping invalid file data: %s",
                    file_data
                )

                continue


            file_chunks = self._chunk_single_file(
                file_data,
                repository_path
            )


            all_chunks.extend(
                file_chunks
            )


        print(
            "TOTAL CHUNKS GENERATED:",
            len(all_chunks)
        )


        return all_chunks



    def _chunk_single_file(
        self,
        file_data: Dict[str, Any],
        repository_path: str
    ) -> List[Dict[str, Any]]:


        content = file_data.get(
            "content",
            ""
        )

        file_path = file_data.get(
            "path",
            ""
        )

        extension = file_data.get(
            "extension",
            ""
        )


        if not self._is_valid_content(content):

            logger.warning(
                "Skipping empty file: %s",
                file_path
            )

            return []


        chunks_text = self.text_splitter.split_text(
            content
        )


        chunk_dicts = []


        for index, chunk_text in enumerate(chunks_text):

            chunk_dicts.append(
                {
                    "id": str(uuid.uuid4()),

                    "repository_path": repository_path,

                    "file_path": file_path,

                    "extension": extension,

                    "chunk_index": index,

                    "total_chunks": len(chunks_text),

                    "content": chunk_text
                }
            )


        logger.info(
            "Created %d chunks from %s",
            len(chunk_dicts),
            file_path
        )


        return chunk_dicts



    def _is_valid_content(
        self,
        content: str
    ) -> bool:

        return bool(
            content
            and
            str(content).strip()
        )