from pydantic_settings import BaseSettings  # Changed from pydantic
from typing import Optional


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://cs2tracker:changeme@localhost:5432/cs2_giveaways"
    YOUTUBE_API_KEY: Optional[str] = None

    # Scraping settings
    SCRAPE_INTERVAL_MINUTES: int = 120
    MAX_RESULTS_PER_SEARCH: int = 50

    class Config:
        env_file = ".env"


settings = Settings()