from sqlalchemy import Column, Integer, String, DateTime, Text, Enum, JSON
from sqlalchemy.sql import func
from app.database import Base
import enum


class GiveawayStatus(str, enum.Enum):
    NEW = "new"
    ENTERED = "entered"
    EXPIRED = "expired"
    IGNORED = "ignored"


class Platform(str, enum.Enum):
    YOUTUBE = "youtube"
    REDDIT = "reddit"
    TWITTER = "twitter"
    DISCORD = "discord"


class Giveaway(Base):
    __tablename__ = "giveaways"

    id = Column(Integer, primary_key=True, index=True)
    platform = Column(Enum(Platform), nullable=False)
    title = Column(String(500), nullable=False)
    description = Column(Text)
    url = Column(String(1000), nullable=False, unique=True)
    prize_description = Column(String(500))
    end_date = Column(DateTime, nullable=True)
    requirements = Column(JSON)  # Store as list of strings
    status = Column(Enum(GiveawayStatus), default=GiveawayStatus.NEW)
    effort_score = Column(Integer, default=0)  # 1-10 based on requirements
    estimated_value = Column(Integer, nullable=True)  # In USD cents
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # YouTube specific fields
    video_id = Column(String(50), nullable=True)
    channel_name = Column(String(200), nullable=True)
    channel_id = Column(String(50), nullable=True)


class ScrapeLog(Base):
    __tablename__ = "scrape_logs"

    id = Column(Integer, primary_key=True, index=True)
    platform = Column(Enum(Platform), nullable=False)
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    items_found = Column(Integer, default=0)
    items_new = Column(Integer, default=0)
    status = Column(String(50))  # success, failed, partial
    error_message = Column(Text, nullable=True)