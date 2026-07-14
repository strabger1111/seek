"""
Scraper Base Module
Defines the abstract base class for all site adapters.
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class BidItem:
    """Unified bid item structure."""
    title: str
    publish_time: str  # Original time string
    publish_date: Optional[datetime] = None  # Parsed datetime
    source: str = ""  # Source site name
    source_url: str = ""
    content: str = ""  # Core content summary
    detail_url: str = ""
    attachment_urls: List[str] = field(default_factory=list)
    
    def to_dict(self):
        return {
            "title": self.title,
            "publish_time": self.publish_time,
            "source": self.source,
            "source_url": self.source_url,
            "content": self.content[:500] if self.content else "",
            "detail_url": self.detail_url,
            "attachment_urls": self.attachment_urls,
        }


class BaseScraper(ABC):
    """Abstract base class for site-specific scrapers."""
    
    def __init__(self):
        self.name = self.__class__.__name__
    
    @abstractmethod
    def search(self, keyword: str, region: str = "", 
               max_pages: int = 3) -> List[BidItem]:
        """Search for bidding information.
        
        Args:
            keyword: Search keyword
            region: Region filter
            max_pages: Max pages to scrape
            
        Returns:
            List of BidItem
        """
        pass
    
    def needs_login(self) -> bool:
        """Whether this scraper requires login."""
        return False
