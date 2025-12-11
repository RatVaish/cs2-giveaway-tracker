from typing import List, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
import re
import logging
from ntscraper import Nitter

from app.scrapers.base_scraper import BaseScraper
from app.models import Platform, Giveaway, GiveawayStatus

logger = logging.getLogger(__name__)


class TwitterScraper(BaseScraper):
    def __init__(self, db: Session):
        super().__init__(db, Platform.TWITTER)
        # Simplified initialization - no skip_instance_check parameter
        self.scraper = Nitter(log_level=1)

    async def scrape(self) -> List[Dict[str, Any]]:
        """Scrape Twitter for CS2/CSGO giveaways"""
        self.start_scrape_log()
        all_giveaways = []

        try:
            # Search terms
            search_queries = [
                "CS2 giveaway",
                "CSGO giveaway",
                "Counter Strike 2 giveaway",
            ]

            for query in search_queries:
                logger.info(f"Searching Twitter for: {query}")
                tweets = await self._search_tweets(query)
                all_giveaways.extend(tweets)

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
            logger.error(f"Error during Twitter scraping: {str(e)}")
            self.complete_scrape_log(0, 0, status="failed", error=str(e))
            return []

    async def _search_tweets(self, query: str, max_results: int = 50) -> List[Dict[str, Any]]:
        """Search for tweets"""
        giveaways = []

        try:
            logger.info(f"Searching Twitter for: {query}")

            # Get tweets from last 7 days
            tweets = self.scraper.get_tweets(query, mode='term', number=max_results)

            logger.info(f"Raw tweets response type: {type(tweets)}")
            logger.info(f"Raw tweets response: {tweets}")

            if not tweets:
                logger.warning(f"No tweets object returned for query: {query}")
                return []

            if isinstance(tweets, dict) and 'tweets' in tweets:
                tweet_list = tweets['tweets']
                logger.info(f"Found {len(tweet_list)} tweets for query: {query}")
            else:
                logger.warning(f"Unexpected tweets format for query: {query}")
                return []

            for tweet in tweet_list:
                try:
                    tweet_data = self._parse_tweet(tweet)
                    if tweet_data:
                        logger.info(f"Parsed tweet: {tweet_data['text'][:50]}")
                        if self._is_likely_giveaway(tweet_data):
                            logger.info(f"✓ Valid giveaway tweet")
                            giveaways.append(tweet_data)
                        else:
                            logger.info(f"✗ Filtered out tweet")
                except Exception as e:
                    logger.error(f"Error parsing tweet: {str(e)}")
                    continue

            logger.info(f"Returning {len(giveaways)} valid giveaways for query: {query}")
            return giveaways

        except Exception as e:
            logger.error(f"Error searching tweets: {str(e)}", exc_info=True)
            return []

    def _parse_tweet(self, tweet: Dict) -> Dict[str, Any]:
        """Parse tweet data"""
        try:
            text = tweet.get('text', '')
            link = tweet.get('link', '')
            date_str = tweet.get('date', '')
            user = tweet.get('user', {})
            username = user.get('username', '') if isinstance(user, dict) else ''

            # Parse date
            try:
                tweet_date = datetime.strptime(date_str, "%b %d, %Y · %I:%M %p UTC")
            except:
                tweet_date = datetime.now()

            # Only include recent tweets (last 30 days)
            if (datetime.now() - tweet_date).days > 30:
                return None

            return {
                'text': text,
                'url': link if link.startswith('http') else f'https://twitter.com{link}',
                'username': username,
                'date': tweet_date
            }

        except Exception as e:
            logger.error(f"Error parsing tweet: {str(e)}")
            return None

    def _is_likely_giveaway(self, tweet_data: Dict[str, Any]) -> bool:
        """Check if tweet is a legitimate giveaway"""
        text = tweet_data['text'].lower()

        # Must have giveaway keyword
        giveaway_keywords = ['giveaway', 'free', 'win', 'contest', 'giving away']
        has_giveaway = any(keyword in text for keyword in giveaway_keywords)

        if not has_giveaway:
            return False

        # Must have CS2/CSGO keyword
        cs_keywords = ['cs2', 'csgo', 'counter-strike', 'counter strike', 'skin', 'knife', 'awp']
        has_cs = any(keyword in text for keyword in cs_keywords)

        if not has_cs:
            return False

        # Filter out scams
        scam_keywords = ['dm me', 'send me', 'cash app', 'venmo', 'paypal', 'bitcoin', 'crypto']
        has_scam = any(keyword in text for keyword in scam_keywords)

        if has_scam:
            logger.info(f"Filtered out scam tweet: {text[:50]}")
            return False

        # Check for entry instructions
        entry_keywords = ['like', 'retweet', 'follow', 'comment', 'reply', 'tag', 'rt']
        has_entry = any(keyword in text for keyword in entry_keywords)

        if not has_entry:
            logger.info(f"Filtered out - no entry instructions: {text[:50]}")
            return False

        return True

    def parse_requirements(self, data: Dict[str, Any]) -> List[str]:
        """Extract requirements from tweet"""
        text = data.get('text', '').lower()
        requirements = []

        if 'like' in text or '❤️' in text:
            requirements.append('Like the tweet')

        if 'retweet' in text or 'rt' in text or '🔁' in text:
            requirements.append('Retweet')

        if 'follow' in text:
            requirements.append('Follow the account')

        if 'comment' in text or 'reply' in text:
            requirements.append('Comment/Reply')

        if 'tag' in text:
            requirements.append('Tag friends')

        if 'discord' in text:
            requirements.append('Join Discord')

        if not requirements:
            requirements.append('Check tweet for requirements')

        return requirements

    def calculate_effort_score(self, requirements: List[str]) -> int:
        """Calculate effort score"""
        base_score = len(requirements)

        # Twitter actions are relatively easy
        easy_actions = ['like', 'retweet', 'follow']
        for req in requirements:
            if any(action in req.lower() for action in easy_actions):
                base_score -= 0.3

        return max(1, min(int(base_score), 10))

    def _save_giveaways(self, giveaways: List[Dict[str, Any]]) -> int:
        """Save giveaways to database"""
        new_count = 0

        for giveaway_data in giveaways:
            try:
                existing = self.db.query(Giveaway).filter(
                    Giveaway.url == giveaway_data['url']
                ).first()

                if not existing:
                    requirements = self.parse_requirements(giveaway_data)

                    giveaway = Giveaway(
                        platform=Platform.TWITTER,
                        title=f"@{giveaway_data['username']}: {giveaway_data['text'][:100]}...",
                        description=giveaway_data['text'][:1000],
                        url=giveaway_data['url'],
                        requirements=requirements,
                        effort_score=self.calculate_effort_score(requirements),
                        prize_description=self._extract_prize(giveaway_data),
                        end_date=datetime.now() + timedelta(days=7)
                    )
                    self.db.add(giveaway)
                    new_count += 1
            except Exception as e:
                logger.error(f"Error saving giveaway: {str(e)}")
                continue

        self.db.commit()
        return new_count

    def _extract_prize(self, tweet_data: Dict[str, Any]) -> str:
        """Extract prize from tweet"""
        text = tweet_data['text'].lower()

        items = ['knife', 'awp', 'ak-47', 'm4a4', 'dragon lore', 'fade', 'doppler']
        found = [item for item in items if item in text]

        if found:
            return f"CS2 {', '.join(found)}"

        value_match = re.search(r'\$(\d+)', text)
        if value_match:
            return f"CS2 skins worth ${value_match.group(1)}"

        return "CS2 items/skins"