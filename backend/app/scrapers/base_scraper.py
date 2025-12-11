from abc import ABC, abstractmethod
from typing import List, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from app.models import ScrapeLog, Platform
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    def __init__(self, db: Session, platform: Platform):
        self.db = db
        self.platform = platform
        self.scrape_log = None

    def start_scrape_log(self):
        """Create a new scrape log entry"""
        self.scrape_log = ScrapeLog(
            platform=self.platform,
            started_at=datetime.now(),
            status="running"
        )
        self.db.add(self.scrape_log)
        self.db.commit()
        logger.info(f"Started scraping {self.platform.value}")

    def complete_scrape_log(self, items_found: int, items_new: int, status: str = "success", error: str = None):
        """Update scrape log on completion"""
        if self.scrape_log:
            self.scrape_log.completed_at = datetime.now()
            self.scrape_log.items_found = items_found
            self.scrape_log.items_new = items_new
            self.scrape_log.status = status
            self.scrape_log.error_message = error
            self.db.commit()
            logger.info(f"Completed scraping {self.platform.value}: {items_found} found, {items_new} new")

    @abstractmethod
    async def scrape(self) -> List[Dict[str, Any]]:
        """
        Main scraping method to be implemented by each scraper
        Should return a list of dictionaries containing giveaway data
        """
        pass

    @abstractmethod
    def parse_requirements(self, data: Dict[str, Any]) -> List[str]:
        """
        Parse requirements from the scraped data
        Should return a list of requirement strings
        """
        pass

    @abstractmethod
    def calculate_effort_score(self, requirements: List[str]) -> int:
        """
        Calculate effort score (1-10) based on requirements
        1 = very easy (just click a link)
        10 = very hard (multiple social media follows, joins, etc.)
        """
        pass