from pathlib import Path
from git import Repo, exc
import shutil
import logging
import stat
import os

logger = logging.getLogger(__name__)


def handle_remove_readonly(func, path, exc_info):
    """
    Error handler for ``shutil.rmtree``.
    If the error is due to an access error (read only file)
    it attempts to add write permission and then retries.
    """
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except Exception as e:
        logger.warning(f"Failed to remove {path}: {e}")


class GitService:
    """
    Service responsible for cloning and updating GitHub repositories.
    """

    def __init__(self):
        self.base_path = Path("repositories").resolve()
        self.base_path.mkdir(
            parents=True,
            exist_ok=True
        )


    def clone(self, github_url: str):
        """
        Clone repository if not exists.
        If exists:
        - pull latest changes if valid git repo
        - remove corrupted folder and clone again
        """

        repository_name = (
            github_url
            .rstrip("/")
            .split("/")[-1]
            .replace(".git", "")
        )

        destination = self.base_path / repository_name

        # Existing repository handling
        if destination.exists():
            try:
                repo = Repo(destination)
                logger.info(
                    "Existing git repository found. Pulling latest changes..."
                )
                origin = repo.remotes.origin
                origin.pull()
                logger.info("Repository updated successfully")
                return str(destination)
            except exc.InvalidGitRepositoryError as e:
                logger.warning(
                    "Invalid repository folder detected: %s",
                    e
                )
                # Remove corrupted folder with readonly handler for Windows
                shutil.rmtree(
                    destination,
                    ignore_errors=False,
                    onerror=handle_remove_readonly
                )
            except Exception as e:
                logger.error(f"Unexpected error pulling repo: {e}")
                shutil.rmtree(
                    destination,
                    ignore_errors=False,
                    onerror=handle_remove_readonly
                )

        # Fresh clone
        logger.info(
            "Cloning repository %s",
            github_url
        )
        try:
            Repo.clone_from(
                github_url,
                destination
            )
            logger.info("Repository cloned at %s", destination)
        except exc.GitCommandError as e:
            logger.error(f"Failed to clone repository: {e}")
            raise

        return str(destination)