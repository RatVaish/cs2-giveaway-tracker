from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.database import init_db, SessionLocal
from app.routers.giveaways import router as giveaways_router  # Changed this line
from app.scrapers.youtube_scraper import YouTubeScraper  # Changed this line
from app.config import settings
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Scheduler for background scraping
scheduler = AsyncIOScheduler()


async def scheduled_scrape():
    """Background task to scrape YouTube periodically"""
    logger.info("Running scheduled YouTube scrape...")
    db = SessionLocal()
    try:
        scraper = YouTubeScraper(db)
        await scraper.scrape()
    except Exception as e:
        logger.error(f"Error in scheduled scrape: {str(e)}")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting CS2 Giveaway Tracker API...")
    init_db()
    logger.info("Database initialized")

    # Start background scheduler
    scheduler.add_job(
        scheduled_scrape,
        IntervalTrigger(minutes=settings.SCRAPE_INTERVAL_MINUTES),
        id="youtube_scraper",
        replace_existing=True
    )
    scheduler.start()
    logger.info(f"Scheduler started - scraping every {settings.SCRAPE_INTERVAL_MINUTES} minutes")

    yield

    # Shutdown
    scheduler.shutdown()
    logger.info("Scheduler stopped")


app = FastAPI(
    title="CS2 Giveaway Tracker API",
    description="API for tracking CS2/CSGO giveaways across platforms",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(giveaways_router)  # Changed this line


@app.get("/")
async def root():
    return {
        "message": "CS2 Giveaway Tracker API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}