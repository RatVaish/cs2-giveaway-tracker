from typing import List, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import re
import logging

from app.scrapers.base_scraper import BaseScraper
from app.models import Platform, Giveaway, GiveawayStatus
from app.config import settings

logger = logging.getLogger(__name__)


class YouTubeScraper(BaseScraper):
    def __init__(self, db: Session):
        super().__init__(db, Platform.YOUTUBE)
        self.youtube = None
        if settings.YOUTUBE_API_KEY:
            self.youtube = build('youtube', 'v3', developerKey=settings.YOUTUBE_API_KEY)

    async def scrape(self) -> List[Dict[str, Any]]:
        """Scrape YouTube for CS2/CSGO giveaways"""
        if not self.youtube:
            logger.error("YouTube API key not configured")
            return []

        self.start_scrape_log()
        all_giveaways = []

        try:
            # Search queries for CS2/CSGO giveaways
            search_queries = [
                "CS2 giveaway",
                "CSGO giveaway",
                "Counter Strike 2 giveaway",
                "CS2 skin giveaway",
                "free CS2 skins"
            ]

            for query in search_queries:
                logger.info(f"Searching YouTube for: {query}")
                giveaways = await self._search_videos(query)
                all_giveaways.extend(giveaways)

            # Remove duplicates based on video_id
            unique_giveaways = {g['video_id']: g for g in all_giveaways}.values()
            unique_giveaways = list(unique_giveaways)

            # Save to database
            new_count = self._save_giveaways(unique_giveaways)

            self.complete_scrape_log(
                items_found=len(unique_giveaways),
                items_new=new_count,
                status="success"
            )

            return unique_giveaways

        except Exception as e:
            logger.error(f"Error during YouTube scraping: {str(e)}")
            self.complete_scrape_log(0, 0, status="failed", error=str(e))
            return []

    async def _search_videos(self, query: str) -> List[Dict[str, Any]]:
        """Search for videos matching the query"""
        try:
            # Search for videos published in the last 30 days
            published_after = (datetime.now() - timedelta(days=30)).isoformat() + 'Z'

            request = self.youtube.search().list(
                part="snippet",
                q=query,
                type="video",
                maxResults=settings.MAX_RESULTS_PER_SEARCH,
                publishedAfter=published_after,
                relevanceLanguage="en",
                order="date"
            )

            response = request.execute()
            giveaways = []

            for item in response.get('items', []):
                video_id = item['id']['videoId']
                snippet = item['snippet']

                # Get video details including description
                video_details = await self._get_video_details(video_id)

                if video_details and self._is_likely_giveaway(video_details):
                    giveaway_data = self._parse_video_to_giveaway(video_details)
                    giveaways.append(giveaway_data)

            return giveaways

        except HttpError as e:
            logger.error(f"YouTube API error: {str(e)}")
            return []

    async def _get_video_details(self, video_id: str) -> Dict[str, Any]:
        """Get detailed information about a video"""
        try:
            request = self.youtube.videos().list(
                part="snippet,contentDetails",
                id=video_id
            )
            response = request.execute()

            if response.get('items'):
                return response['items'][0]
            return None

        except HttpError as e:
            logger.error(f"Error fetching video details for {video_id}: {str(e)}")
            return None

    def _is_likely_giveaway(self, video_details: Dict[str, Any]) -> bool:
        """Check if video is likely a legitimate giveaway"""
        snippet = video_details.get('snippet', {})
        content_details = video_details.get('contentDetails', {})

        title = snippet.get('title', '').lower()
        description = snippet.get('description', '').lower()

        # Check if it's a livestream
        if snippet.get('liveBroadcastContent') in ['live', 'upcoming']:
            logger.info(f"Filtered out livestream: {title}")
            return False

        # Parse video duration (exclude very short or very long videos)
        duration = content_details.get('duration', '')
        if not self._is_valid_duration(duration):
            logger.info(f"Filtered out due to duration: {title}")
            return False

        # Positive giveaway indicators
        giveaway_keywords = ['giveaway', 'free', 'win', 'contest', 'prize', 'giving away']
        cs_keywords = ['cs2', 'csgo', 'counter-strike', 'counter strike', 'skin', 'knife', 'awp', 'items']

        has_giveaway = any(keyword in title or keyword in description for keyword in giveaway_keywords)
        has_cs = any(keyword in title or keyword in description for keyword in cs_keywords)

        if not (has_giveaway and has_cs):
            return False

        # Negative indicators (scams, fake giveaways)
        scam_keywords = [
            'free robux', 'free vbucks', 'hack', 'cheat', 'generator',
            'free steam wallet', 'steam code generator', 'unlimited',
            'glitch', 'exploit', 'cracked', '100% working'
        ]

        has_scam_indicators = any(keyword in title or keyword in description for keyword in scam_keywords)
        if has_scam_indicators:
            logger.info(f"Filtered out scam indicator: {title}")
            return False

        # Check for actual entry instructions in description
        has_entry_instructions = self._has_entry_instructions(description)
        if not has_entry_instructions:
            logger.info(f"Filtered out - no entry instructions: {title}")
            return False

        return True

    def _is_valid_duration(self, duration_str: str) -> bool:
        """
        Check if video duration is reasonable for a giveaway (2-30 minutes)
        Duration format: PT15M33S (15 minutes 33 seconds)
        """
        import re

        if not duration_str:
            return False

        try:
            # Parse ISO 8601 duration format
            hours = 0
            minutes = 0
            seconds = 0

            hours_match = re.search(r'(\d+)H', duration_str)
            minutes_match = re.search(r'(\d+)M', duration_str)
            seconds_match = re.search(r'(\d+)S', duration_str)

            if hours_match:
                hours = int(hours_match.group(1))
            if minutes_match:
                minutes = int(minutes_match.group(1))
            if seconds_match:
                seconds = int(seconds_match.group(1))

            total_seconds = hours * 3600 + minutes * 60 + seconds

            # Reasonable giveaway video: 2-30 minutes (120-1800 seconds)
            # Excludes very short clips and long livestream VODs
            return 120 <= total_seconds <= 1800

        except Exception as e:
            logger.error(f"Error parsing duration {duration_str}: {str(e)}")
            return False

    def _has_entry_instructions(self, description: str) -> bool:
        """
        Check if description contains actual entry instructions
        """
        # Common entry instruction patterns
        entry_patterns = [
            r'how to enter',
            r'to enter',
            r'entry.*:',
            r'steps.*:',
            r'requirements.*:',
            r'1\.',  # Numbered lists (1. Like, 2. Subscribe, etc.)
            r'subscribe.*and',
            r'like.*and.*comment',
            r'follow.*and',
            r'join.*discord',
            r'rules.*:',
        ]

        import re
        return any(re.search(pattern, description, re.IGNORECASE) for pattern in entry_patterns)

    def _parse_video_to_giveaway(self, video_details: Dict[str, Any]) -> Dict[str, Any]:
        """Parse video details into giveaway data structure"""
        snippet = video_details.get('snippet', {})
        video_id = video_details.get('id', '')

        title = snippet.get('title', '')
        description = snippet.get('description', '')
        channel_name = snippet.get('channelTitle', '')
        channel_id = snippet.get('channelId', '')

        # Extract requirements from description
        requirements = self.parse_requirements({'description': description})

        # Try to extract end date from description
        end_date = self._extract_end_date(description)

        # Extract prize info
        prize_description = self._extract_prize_description(title, description)

        return {
            'platform': Platform.YOUTUBE,
            'title': title,
            'description': description[:1000] if description else None,
            'url': f'https://www.youtube.com/watch?v={video_id}',
            'video_id': video_id,
            'channel_name': channel_name,
            'channel_id': channel_id,
            'requirements': requirements,
            'effort_score': self.calculate_effort_score(requirements),
            'end_date': end_date,
            'prize_description': prize_description
        }

    def parse_requirements(self, data: Dict[str, Any]) -> List[str]:
        """Extract requirements from video description with better parsing"""
        description = data.get('description', '').lower()
        requirements = []

        # Look for numbered lists (most giveaways use this format)
        numbered_reqs = self._extract_numbered_requirements(description)
        if numbered_reqs:
            return numbered_reqs

        # Fallback to keyword detection
        if 'like' in description or '👍' in description or 'thumbs up' in description:
            requirements.append('Like the video')

        if 'subscribe' in description or 'sub' in description or '🔔' in description:
            requirements.append('Subscribe to channel')

        if 'comment' in description or '💬' in description or 'leave a comment' in description:
            requirements.append('Leave a comment')

        if 'discord' in description and ('join' in description or 'server' in description):
            requirements.append('Join Discord server')

        if 'twitter' in description or 'tweet' in description or 'x.com' in description:
            requirements.append('Follow on Twitter/X')

        if 'instagram' in description and 'follow' in description:
            requirements.append('Follow on Instagram')

        if 'steam' in description and 'group' in description:
            requirements.append('Join Steam group')

        if 'share' in description or 'retweet' in description:
            requirements.append('Share/Retweet')

        if not requirements:
            requirements.append('Check video description for requirements')

        return requirements

    def _extract_numbered_requirements(self, description: str) -> List[str]:
        """
        Extract requirements from numbered lists in description
        Example: "1. Like the video" or "1) Subscribe"
        """
        import re
        requirements = []

        # Match patterns like "1.", "1)", "Step 1:", etc.
        pattern = r'(?:^|\n)\s*(?:\d+[\.):]|step\s+\d+:)\s*(.+?)(?=\n|$)'
        matches = re.finditer(pattern, description, re.MULTILINE | re.IGNORECASE)

        for match in matches:
            req = match.group(1).strip()
            # Clean up and truncate if too long
            if len(req) > 100:
                req = req[:100] + '...'
            if req:
                requirements.append(req)

        # Limit to first 10 requirements
        return requirements[:10] if requirements else []

    def calculate_effort_score(self, requirements: List[str]) -> int:
        """Calculate effort score based on number and type of requirements"""
        base_score = len(requirements)

        # Adjust based on difficulty of requirements
        hard_requirements = ['discord', 'steam group', 'share']
        for req in requirements:
            if any(hard in req.lower() for hard in hard_requirements):
                base_score += 1

        # Cap at 10
        return min(base_score, 10)

    def _extract_end_date(self, description: str) -> datetime:
        """Try to extract giveaway end date from description"""
        # Look for common date patterns
        date_patterns = [
            r'end[s]?\s+(?:on\s+)?(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'until\s+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'closes?\s+(?:on\s+)?(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
        ]

        for pattern in date_patterns:
            match = re.search(pattern, description, re.IGNORECASE)
            if match:
                # For now, just return a default date
                # TODO: Properly parse the extracted date
                return datetime.now() + timedelta(days=7)

        # Default to 7 days from now if no date found
        return datetime.now() + timedelta(days=7)

    def _extract_prize_description(self, title: str, description: str) -> str:
        """Extract what's being given away"""
        # Common CS2 items
        items = ['knife', 'awp', 'ak-47', 'ak47', 'm4a4', 'm4a1-s', 'dragon lore', 'asiimov', 'fade', 'doppler']

        combined = f"{title} {description}".lower()

        found_items = [item for item in items if item in combined]

        if found_items:
            return f"CS2 {', '.join(found_items)}"

        # Look for value mentions
        value_match = re.search(r'\$(\d+)', combined)
        if value_match:
            return f"CS2 skins worth ${value_match.group(1)}"

        return "CS2 items/skins"

    def _save_giveaways(self, giveaways: List[Dict[str, Any]]) -> int:
        """Save giveaways to database, avoiding duplicates"""
        new_count = 0

        for giveaway_data in giveaways:
            # Check if already exists
            existing = self.db.query(Giveaway).filter(
                Giveaway.url == giveaway_data['url']
            ).first()

            if not existing:
                giveaway = Giveaway(**giveaway_data)
                self.db.add(giveaway)
                new_count += 1

        self.db.commit()
        return new_count