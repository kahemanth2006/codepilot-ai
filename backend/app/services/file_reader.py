import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class FileReaderService:
    """
    Reads source code files from a repository.
    """

    SUPPORTED_EXTENSIONS = {
        ".py",
        ".js",
        ".jsx",
        ".ts",
        ".tsx",
        ".java",
        ".cpp",
        ".c",
        ".h",
        ".html",
        ".css",
        ".md",
        ".json",
        ".yaml",
        ".yml"
    }


    def __init__(self):
        pass


    def read_directory(self, directory_path):
        """
        Read all supported files inside repository.
        """

        files = []

        directory = Path(directory_path)

        logger.info(
            "Reading repository directory: %s",
            directory
        )


        if not directory.exists():
            logger.error(
                "Repository path does not exist: %s",
                directory
            )
            return []


        if not directory.is_dir():
            logger.error(
                "Path is not a directory: %s",
                directory
            )
            return []


        self._scan_directory(
            directory,
            files
        )


        logger.info(
            "Total files loaded: %d",
            len(files)
        )


        if files:
            logger.info(
                "Sample file: %s",
                files[0]["path"]
            )


        return files



    def _scan_directory(self, directory, files):

        try:

            for item in directory.iterdir():

                if item.is_dir():

                    if item.name in {
                        ".git",
                        "node_modules",
                        "__pycache__",
                        ".venv",
                        "venv",
                        "dist",
                        "build"
                    }:
                        continue


                    self._scan_directory(
                        item,
                        files
                    )


                elif item.is_file():

                    if item.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
                        continue


                    try:

                        content = item.read_text(
                            encoding="utf-8",
                            errors="ignore"
                        )


                        if not content.strip():
                            continue


                        files.append(
                            {
                                "path": str(item),
                                "filename": item.name,
                                "extension": item.suffix.lower(),
                                "content": content
                            }
                        )


                    except Exception as e:

                        logger.warning(
                            "Failed reading %s : %s",
                            item,
                            e
                        )

        except Exception as e:

            logger.error(
                "Directory scanning failed %s : %s",
                directory,
                e
            )