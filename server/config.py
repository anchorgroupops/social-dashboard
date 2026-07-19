from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    db_path: str = "data/anchor_social.db"
    gemini_api_key: str = ""
    scrape_schedule_hour: int = 7
    scrape_schedule_minute: int = 0
    draft_schedule_hour: int = 7
    draft_schedule_minute: int = 30
    postiz_enabled: bool = False
    postiz_url: str = "http://localhost:5000"
    cookies_path: str = "data/cookies.json"
    source_urls_path: str = "data/source_urls.json"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    @property
    def db_url(self) -> str:
        return f"sqlite:///{self.db_path}"

    @property
    def project_root(self) -> Path:
        return Path(__file__).parent.parent


settings = Settings()
