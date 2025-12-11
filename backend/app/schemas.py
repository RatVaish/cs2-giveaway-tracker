from pydantic import BaseModel, ConfigDict  # Add ConfigDict
from typing import Optional, List
from datetime import datetime
from app.models import GiveawayStatus, Platform


class GiveawayBase(BaseModel):
    platform: Platform
    title: str
    description: Optional[str] = None
    url: str
    prize_description: Optional[str] = None
    end_date: Optional[datetime] = None
    requirements: Optional[List[str]] = []
    effort_score: Optional[int] = 0
    estimated_value: Optional[int] = None
    video_id: Optional[str] = None
    channel_name: Optional[str] = None
    channel_id: Optional[str] = None


class GiveawayCreate(GiveawayBase):
    pass


class GiveawayUpdate(BaseModel):
    status: Optional[GiveawayStatus] = None
    prize_description: Optional[str] = None
    estimated_value: Optional[int] = None


class GiveawayResponse(GiveawayBase):
    id: int
    status: GiveawayStatus
    created_at: datetime
    updated_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)  # Changed from Config class


class ScrapeLogResponse(BaseModel):
    id: int
    platform: Platform
    started_at: datetime
    completed_at: Optional[datetime]
    items_found: int
    items_new: int
    status: str
    error_message: Optional[str]

    model_config = ConfigDict(from_attributes=True)  # Changed from Config class


class GiveawayStats(BaseModel):
    total: int
    new: int
    entered: int
    expired: int
    ignored: int
    by_platform: dict