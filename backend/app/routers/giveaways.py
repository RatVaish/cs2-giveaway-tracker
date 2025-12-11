from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from typing import List, Optional
from datetime import datetime

from app.database import get_db
from app.models import Giveaway, GiveawayStatus, Platform, ScrapeLog
from app.schemas import GiveawayResponse, GiveawayUpdate, GiveawayStats, ScrapeLogResponse
from app.scrapers import YouTubeScraper

router = APIRouter(prefix="/api/giveaways", tags=["giveaways"])


@router.get("/", response_model=List[GiveawayResponse])
async def get_giveaways(
        status: Optional[GiveawayStatus] = None,
        platform: Optional[Platform] = None,
        skip: int = 0,
        limit: int = 100,
        sort_by: str = "created_at",
        db: Session = Depends(get_db)
):
    """Get all giveaways with optional filtering"""
    query = db.query(Giveaway)

    if status:
        query = query.filter(Giveaway.status == status)

    if platform:
        query = query.filter(Giveaway.platform == platform)

    # Sort by created_at desc by default
    if sort_by == "created_at":
        query = query.order_by(desc(Giveaway.created_at))
    elif sort_by == "end_date":
        query = query.order_by(Giveaway.end_date.asc())
    elif sort_by == "effort_score":
        query = query.order_by(Giveaway.effort_score.asc())

    giveaways = query.offset(skip).limit(limit).all()
    return giveaways


@router.get("/stats", response_model=GiveawayStats)
async def get_stats(db: Session = Depends(get_db)):
    """Get statistics about giveaways"""
    total = db.query(Giveaway).count()

    # Count by status
    new_count = db.query(Giveaway).filter(Giveaway.status == GiveawayStatus.NEW).count()
    entered_count = db.query(Giveaway).filter(Giveaway.status == GiveawayStatus.ENTERED).count()
    expired_count = db.query(Giveaway).filter(Giveaway.status == GiveawayStatus.EXPIRED).count()
    ignored_count = db.query(Giveaway).filter(Giveaway.status == GiveawayStatus.IGNORED).count()

    # Count by platform
    platform_counts = db.query(
        Giveaway.platform, func.count(Giveaway.id)
    ).group_by(Giveaway.platform).all()

    by_platform = {platform.value: count for platform, count in platform_counts}

    return GiveawayStats(
        total=total,
        new=new_count,
        entered=entered_count,
        expired=expired_count,
        ignored=ignored_count,
        by_platform=by_platform
    )


@router.get("/{giveaway_id}", response_model=GiveawayResponse)
async def get_giveaway(giveaway_id: int, db: Session = Depends(get_db)):
    """Get a specific giveaway by ID"""
    giveaway = db.query(Giveaway).filter(Giveaway.id == giveaway_id).first()
    if not giveaway:
        raise HTTPException(status_code=404, detail="Giveaway not found")
    return giveaway


@router.patch("/{giveaway_id}", response_model=GiveawayResponse)
async def update_giveaway(
        giveaway_id: int,
        update_data: GiveawayUpdate,
        db: Session = Depends(get_db)
):
    """Update a giveaway (typically to change status)"""
    giveaway = db.query(Giveaway).filter(Giveaway.id == giveaway_id).first()
    if not giveaway:
        raise HTTPException(status_code=404, detail="Giveaway not found")

    # Update fields
    if update_data.status is not None:
        giveaway.status = update_data.status
    if update_data.prize_description is not None:
        giveaway.prize_description = update_data.prize_description
    if update_data.estimated_value is not None:
        giveaway.estimated_value = update_data.estimated_value

    giveaway.updated_at = datetime.now()
    db.commit()
    db.refresh(giveaway)

    return giveaway


@router.delete("/{giveaway_id}")
async def delete_giveaway(giveaway_id: int, db: Session = Depends(get_db)):
    """Delete a giveaway"""
    giveaway = db.query(Giveaway).filter(Giveaway.id == giveaway_id).first()
    if not giveaway:
        raise HTTPException(status_code=404, detail="Giveaway not found")

    db.delete(giveaway)
    db.commit()

    return {"message": "Giveaway deleted successfully"}


@router.post("/scrape/youtube")
async def trigger_youtube_scrape(db: Session = Depends(get_db)):
    """Manually trigger YouTube scraping"""
    scraper = YouTubeScraper(db)
    giveaways = await scraper.scrape()

    return {
        "message": "YouTube scraping completed",
        "giveaways_found": len(giveaways)
    }


@router.post("/scrape/reddit")
async def trigger_reddit_scrape(db: Session = Depends(get_db)):
    """Manually trigger Reddit scraping"""
    from app.scrapers import RedditScraper
    scraper = RedditScraper(db)
    giveaways = await scraper.scrape()

    return {
        "message": "Reddit scraping completed",
        "giveaways_found": len(giveaways)
    }


@router.post("/scrape/twitter")
async def trigger_twitter_scrape(db: Session = Depends(get_db)):
    """Manually trigger Twitter scraping"""
    from app.scrapers import TwitterScraper
    scraper = TwitterScraper(db)
    giveaways = await scraper.scrape()

    return {
        "message": "Twitter scraping completed",
        "giveaways_found": len(giveaways)
    }


@router.get("/logs/recent", response_model=List[ScrapeLogResponse])
async def get_recent_scrape_logs(
        limit: int = 10,
        db: Session = Depends(get_db)
):
    """Get recent scraping logs"""
    logs = db.query(ScrapeLog).order_by(desc(ScrapeLog.started_at)).limit(limit).all()
    return logs