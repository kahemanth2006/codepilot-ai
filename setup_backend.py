import os

base = os.path.join(os.path.dirname(__file__), "backend")

dirs = [
    "app/api/v1", "app/core", "app/database", "app/models",
    "app/schemas", "app/services", "app/rag", "app/agents",
    "app/tools", "app/utils", "tests",
]
for d in dirs:
    os.makedirs(os.path.join(base, d), exist_ok=True)

init_files = [
    "app/__init__.py", "app/api/__init__.py", "app/api/v1/__init__.py",
    "app/core/__init__.py", "app/database/__init__.py", "app/models/__init__.py",
    "app/schemas/__init__.py", "app/services/__init__.py", "app/rag/__init__.py",
    "app/agents/__init__.py", "app/tools/__init__.py", "app/utils/__init__.py",
    "tests/__init__.py",
]
for f in init_files:
    open(os.path.join(base, f), "w").close()

files = {
    "app/main.py": '''\
from fastapi import FastAPI

app = FastAPI(title="CodePilot AI", version="0.1.0")


@app.get("/health")
def health():
    return {"status": "ok"}
''',
    "app/core/config.py": '''\
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "CodePilot AI"
    debug: bool = False

    model_config = {"env_file": ".env"}


settings = Settings()
''',
    "requirements.txt": '''\
fastapi==0.111.0
uvicorn[standard]==0.29.0
pydantic==2.7.1
pydantic-settings==2.2.1
python-dotenv==1.0.1
''',
    ".env": '''\
APP_NAME=CodePilot AI
DEBUG=false
''',
    ".gitignore": '''\
__pycache__/
*.py[cod]
.env
.venv/
venv/
*.egg-info/
.pytest_cache/
.mypy_cache/
''',
}

for path, content in files.items():
    with open(os.path.join(base, path), "w") as f:
        f.write(content)

print("Backend structure created successfully.")
