from pathlib import Path
from pydantic_settings import BaseSettings


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
DATA_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    app_name: str = "Autonomous Business Decision Intelligence System (ABDIS)"
    database_url: str = f"sqlite:///{(DATA_DIR / 'abdis.db').as_posix()}"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b"
    max_critic_loops: int = 2

    class Config:
        env_file = ".env"


settings = Settings()
