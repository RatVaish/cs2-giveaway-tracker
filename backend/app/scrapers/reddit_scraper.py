from typing import List, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
import requests
from bs4 import BeautifulSoup
import re
import logging
import time

from app.scrapers.base_scraper import BaseScraper
from app.models import Platform, Giveaway, GiveawayStatus

logger = logging.getLogger(__name__)


class RedditScraper(BaseScraper):
    def __init__(self, db: Session):
        super().__init__(db, Platform.REDDIT)
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        self.base_url = 'https://old.reddit.com'  # Using old Reddit for easier scraping

    async def scrape(self) -> List[Dict[str, Any]]:
        """Scrape Reddit for CS2/CSGO giveaways"""
        self.start_scrape_log()
        all_giveaways = []

        try:
            # Subreddits to monitor
            subreddits = [
                'GlobalOffensive',
                'csgo',
                'RandomActsOfCSGO',
                'cs2'
            ]

            for subreddit in subreddits:
                logger.info(f"Scraping r/{subreddit}")
                giveaways = await self._scrape_subreddit(subreddit)
                all_giveaways.extend(giveaways)
                time.sleep(2)  # Be nice to Reddit servers

            # Remove duplicates
            unique_giveaways = {g['url']: g for g in all_giveaways}.values()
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
            logger.error(f"Error during Reddit scraping: {str(e)}")
            self.complete_scrape_log(0, 0, status="failed", error=str(e))
            return []

    async def _scrape_subreddit(self, subreddit: str) -> List[Dict[str, Any]]:
        """Scrape a specific subreddit for giveaways"""
        giveaways = []

        try:
            # Search for giveaway posts
            search_url = f'{self.base_url}/r/{subreddit}/search?q=giveaway&restrict_sr=1&sort=new&t=month'

            logger.info(f"Fetching: {search_url}")
            response = requests.get(search_url, headers=self.headers, timeout=10)
            response.raise_for_status()

            logger.info(f"Response status: {response.status_code}")

            soup = BeautifulSoup(response.text, 'html.parser')

            # Find all post entries
            posts = soup.find_all('div', {'class': 'thing'}, limit=25)
            logger.info(f"Found {len(posts)} posts in r/{subreddit}")

            for post in posts:
                try:
                    post_data = self._parse_post(post, subreddit)
                    if post_data:
                        logger.info(f"Parsed post: {post_data['title'][:50]}")
                        if self._is_likely_giveaway(post_data):
                            logger.info(f"✓ Valid giveaway: {post_data['title'][:50]}")
                            giveaways.append(post_data)
                        else:
                            logger.info(f"✗ Filtered out: {post_data['title'][:50]}")
                except Exception as e:
                    logger.error(f"Error parsing post: {str(e)}")
                    continue

            logger.info(f"Returning {len(giveaways)} giveaways from r/{subreddit}")
            return giveaways

        except Exception as e:
            logger.error(f"Error scraping r/{subreddit}: {str(e)}")
            return []

    def _parse_post(self, post_element, subreddit: str) -> Dict[str, Any]:
        """Parse a Reddit post element"""
        try:
            # Get post ID and construct URL
            post_id = post_element.get('data-fullname', '').replace('t3_', '')
            if not post_id:
                return None

            # Get title
            title_elem = post_element.find('a', {'class': 'title'})
            if not title_elem:
                return None

            title = title_elem.text.strip()
            post_url = f'https://reddit.com{title_elem.get("href", "")}'

            # Get post text (if available)
            text_elem = post_element.find('div', {'class': 'expando'})
            post_text = text_elem.text.strip() if text_elem else ""

            # Get post age
            time_elem = post_element.find('time')
            post_date = self._parse_reddit_time(time_elem)

            # Get upvotes (as a quality indicator)
            score_elem = post_element.find('div', {'class': 'score'})
            score = 0
            if score_elem:
                score_text = score_elem.get('title', '0')
                try:
                    score = int(score_text)
                except:
                    score = 0

            return {
                'title': title,
                'url': post_url,
                'text': post_text,
                'subreddit': subreddit,
                'score': score,
                'created_at': post_date
            }

        except Exception as e:
            logger.error(f"Error parsing post element: {str(e)}")
            return None

    def _parse_reddit_time(self, time_elem) -> datetime:
        """Parse Reddit's relative time format"""
        if not time_elem:
            return datetime.now()

        time_text = time_elem.get('title', '')
        try:
            # Reddit uses format like "Tue Dec 10 15:30:45 2024 UTC"
            return datetime.strptime(time_text, "%a %b %d %H:%M:%S %Y %Z")
        except:
            # Fallback to current time if parsing fails
            return datetime.now()

    def _is_likely_giveaway(self, post_data: Dict[str, Any]) -> bool:
        """Check if post is likely a legitimate giveaway"""
        title = post_data['title'].lower()
        text = post_data['text'].lower()
        combined = f"{title} {text}"

        # Must have giveaway keyword
        giveaway_keywords = ['giveaway', 'free', 'win', 'contest', 'giving away']
        has_giveaway = any(keyword in combined for keyword in giveaway_keywords)

        if not has_giveaway:
            return False

        # Must have CS2/CSGO keyword
        cs_keywords = ['cs2', 'csgo', 'counter-strike', 'counter strike', 'skin', 'knife', 'awp', 'items']
        has_cs = any(keyword in combined for keyword in cs_keywords)

        if not has_cs:
            return False

        # Filter out scams
        scam_keywords = ['free robux', 'hack', 'generator', 'glitch', 'exploit', '100% working']
        has_scam = any(keyword in combined for keyword in scam_keywords)

        if has_scam:
            logger.info(f"Filtered out scam: {post_data['title']}")
            return False

        # Check for entry instructions
        has_instructions = self._has_entry_instructions(combined)

        if not has_instructions:
            logger.info(f"Filtered out - no instructions: {post_data['title']}")
            return False

        # Filter out very low quality posts (negative or 0 upvotes)
        if post_data['score'] < 1:
            logger.info(f"Filtered out low quality: {post_data['title']}")
            return False

        return True

    def _has_entry_instructions(self, text: str) -> bool:
        """Check if post contains entry instructions"""
        instruction_patterns = [
            r'how to enter',
            r'to enter',
            r'rules:',
            r'entry:',
            r'requirements:',
            r'steps:',
            r'1\.',
            r'upvote',
            r'comment.*below',
            r'leave.*comment',
        ]

        return any(re.search(pattern, text, re.IGNORECASE) for pattern in instruction_patterns)

    def parse_requirements(self, data: Dict[str, Any]) -> List[str]:
        """Extract requirements from post"""
        text = f"{data.get('title', '')} {data.get('text', '')}".lower()
        requirements = []

        if 'upvote' in text:
            requirements.append('Upvote the post')

        if 'comment' in text:
            requirements.append('Leave a comment')

        if 'steam' in text and ('join' in text or 'group' in text):
            requirements.append('Join Steam group')

        if 'discord' in text:
            requirements.append('Join Discord server')

        if 'twitter' in text or 'follow' in text:
            requirements.append('Follow on social media')

        if not requirements:
            requirements.append('Check post for requirements')

        return requirements

    def calculate_effort_score(self, requirements: List[str]) -> int:
        """Calculate effort score"""
        base_score = len(requirements)

        # Reddit upvotes/comments are easy
        for req in requirements:
            if 'upvote' in req.lower() or 'comment' in req.lower():
                base_score -= 0.5

        return max(1, min(int(base_score), 10))

    def _save_giveaways(self, giveaways: List[Dict[str, Any]]) -> int:
        """Save giveaways to database"""
        new_count = 0

        for giveaway_data in giveaways:
            try:
                # Check if already exists
                existing = self.db.query(Giveaway).filter(
                    Giveaway.url == giveaway_data['url']
                ).first()

                if not existing:
                    # Parse to proper format
                    requirements = self.parse_requirements(giveaway_data)

                    giveaway = Giveaway(
                        platform=Platform.REDDIT,
                        title=giveaway_data['title'],
                        description=giveaway_data['text'][:1000] if giveaway_data['text'] else None,
                        url=giveaway_data['url'],
                        requirements=requirements,
                        effort_score=self.calculate_effort_score(requirements),
                        prize_description=self._extract_prize(giveaway_data),
                        end_date=datetime.now() + timedelta(days=7)  # Estimate
                    )
                    self.db.add(giveaway)
                    new_count += 1
            except Exception as e:
                logger.error(f"Error saving giveaway: {str(e)}")
                continue

        self.db.commit()
        return new_count

    def _extract_prize(self, post_data: Dict[str, Any]) -> str:
        """Extract prize description"""
        combined = f"{post_data['title']} {post_data['text']}".lower()

        items = ['knife', 'awp', 'ak-47', 'm4a4', 'dragon lore', 'fade', 'doppler']
        found = [item for item in items if item in combined]

        if found:
            return f"CS2 {', '.join(found)}"

        # Look for value
        value_match = re.search(r'\$(\d+)', combined)
        if value_match:
            return f"CS2 skins worth ${value_match.group(1)}"

        return "CS2 items/skins"